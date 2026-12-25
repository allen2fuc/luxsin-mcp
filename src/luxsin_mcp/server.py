import json
import math
import re
from ipaddress import ip_address
from typing import Annotated, Any, Literal

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from luxsin_mcp._common.product_schemas import load_schema
from luxsin_mcp._common.device_rules import check_dependencies, dependencies, processing_status
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, field_validator

from .device import Device

Model = Literal["Luxsin-B9", "Luxsin-BD9", "Luxsin-BH9", "Luxsin-X8", "Luxsin-X9"]
ENUMS = load_schema("Enums")
READ = ToolAnnotations(readOnlyHint=True)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False)
mcp = FastMCP(
    "Luxsin",
    instructions=(
        "用户提供设备 IP 时，通过 luxsin_api_connect 连接。音量以 dB 展示。\n\n"
        "当用户想调 EQ 但还没有明确目标时，以调音顾问的方式逐轮询问。"
        "每轮只问一个听感问题，给出 3～4 个易懂的选项（含「不确定」），"
        "等用户回答后，再根据选择决定是否需要追问。"
        "例如，先问想改善低频、人声还是高频；如果选低频，再问想让鼓点更有冲击力、"
        "低音更饱满，还是减少轰鸣。"
        "如果用户说不准，可以请他们用熟悉的歌曲描述听感；仍不确定时，可以给一个小幅、可撤回的试调建议。\n"
        "目标已经明确时，直接进入试调方案。拟定方案前，通过 luxsin_api_peq_list 读取当前预设和状态，"
        "局部调整时保留其余频段及位置。读取 type=10 是旁路，不计入频响，不能写入或用全通代替。生成新方案时未指定复用的旁路位改用 type=4、gain=0，保留合法频率和 Q，否则用 1000 Hz、Q=1，并说明转换。未知类型保留原值，不猜测、不覆盖。用户明确要求应用后再写入设备，同名覆盖前确认用户意图。"
    ),
)
selected_device: Device | None = None


def current_device() -> Device:
    return selected_device if selected_device is not None else Device()


class Filter(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    type: Literal[0, 1, 2, 3, 4, 5, 6, 7] = Field(
        description="仅生成 0～7；7 是全通。10=ByPass 仅限读取，不得写入。"
    )
    fc: Annotated[FiniteFloat, Field(ge=20, le=20_000, description="频率，单位 Hz")]
    gain: Annotated[FiniteFloat, Field(ge=-15, le=15, description="增益，单位 dB")]
    q: Annotated[FiniteFloat, Field(ge=0.1, le=10)]


    @field_validator("type", mode="before")
    @classmethod
    def integer_code(cls, value):
        if type(value) is not int:
            raise ValueError("滤波器类型必须为整数枚举")
        return value


class Preset(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    name: Annotated[str, Field(min_length=1)]
    autoPre: Literal[0, 1]
    preamp: Annotated[FiniteFloat, Field(ge=-15, le=15, description="手动前级增益（dB），autoPre=0 时生效")]
    canDel: Literal[0, 1]
    filters: Annotated[list[Filter], Field(max_length=10)]
    brand: str | None = None
    model: str | None = None
    target: str | None = None
    form: str | None = None


def product_schema(model: Any) -> dict[str, Any]:
    if not isinstance(model, str) or model not in ENUMS["models"]:
        raise ValueError(f"设备返回了不支持的型号：{model!r}")
    return load_schema(model)


async def message_count(device: Device) -> int:
    value = await device.request("GET", "/msgCount")
    if not re.fullmatch(r"-?[0-9]+", value):
        raise ValueError("/msgCount 未返回整数")
    return int(value)


@mcp.tool(annotations=WRITE)
async def luxsin_api_connect(
    ip: Annotated[
        str | None, Field(description="用户提供的设备 IP，例如 192.168.9.130")
    ] = None,
    port: Annotated[
        int | None, Field(ge=1, le=65535, strict=True, description="HTTP 端口，默认 80")
    ] = None,
) -> dict[str, Any]:
    """使用 /msgCount 检查设备连接。提供 IP 时，检查通过后将其设为当前设备。省略 IP 时检查当前设备或环境变量中的默认设备。"""
    global selected_device
    if ip is None:
        if port is not None:
            raise ValueError("指定端口时也需要提供设备 IP")
        device = current_device()
    else:
        try:
            address = ip_address(ip.strip())
        except ValueError as exc:
            raise ValueError("请输入有效的 IPv4 或 IPv6 设备地址") from exc
        host = f"[{address}]" if address.version == 6 else str(address)
        device = Device(f"http://{host}:{port or 80}")

    count = await message_count(device)
    if ip is not None:
        selected_device = device
    return {"connected": True, "msgCount": count, "device_url": str(device.url)}


@mcp.tool(annotations=READ)
async def luxsin_api_identity() -> dict[str, Any]:
    """读取设备标识（getId），包括 MAC 地址。"""
    return await current_device().read("getId")


@mcp.tool(annotations=READ)
async def luxsin_api_schema(
    model: Model, section: Literal["syncData", "syncPeq"] = "syncData"
) -> dict[str, Any]:
    """查看指定机型的接口字段、取值范围、含义和枚举。"""
    return {
        "model": model,
        "section": section,
        "schema": product_schema(model)[section],
        "enums": {
            **ENUMS["shared"].get(section, {}),
            **ENUMS["models"][model].get(section, {}),
        },
    }


@mcp.tool(annotations=READ)
async def luxsin_api_status() -> dict[str, Any]:
    """读取 syncData 状态快照。向用户展示音量时使用 volume_db，保留一位小数。虚拟空间状态 active=生效、bypassed=已配置但被旁路、disabled=禁用、unknown/conflict=无法判断，请告知用户，勿自行修复。"""
    device = current_device()
    state = await device.read("syncData")
    model = state.get("device")
    if (
        isinstance(model, str)
        and model in ENUMS["models"]
        and "virtual_room_enable" in product_schema(model)["syncData"]["properties"]
    ):
        if processing_status(state) in ("unknown", "conflict"):
            state = await device.read("syncData")
        state["virtual_room_status"] = processing_status(state)
    volume = state.get("volume")
    if type(volume) is int and 0 <= volume <= 200:
        state["volume_db"] = volume / 2 - 100
    return state


@mcp.tool(annotations=READ)
async def luxsin_api_msg_count() -> dict[str, int]:
    """读取设备的消息计数，用于检测状态变化。"""
    return {"msgCount": await message_count(current_device())}


@mcp.tool(annotations=WRITE)
async def luxsin_api_refresh() -> dict[str, bool]:
    """调用 /msgAdd，通知设备客户端刷新设置。"""
    return await current_device().write("GET", "/msgAdd")


@mcp.tool(annotations=WRITE)
async def luxsin_api_set_volume(
    volume_db: Annotated[
        FiniteFloat, Field(ge=-100, le=0, description="目标音量，单位 dB，步长 0.5 dB")
    ],
) -> dict[str, Any]:
    """设置设备音量。设备收到的值为 (volume_db + 100) × 2。"""
    if not math.isfinite(volume_db) or not (volume_db * 2).is_integer():
        raise ValueError("音量必须使用 0.5 dB 步长")
    result = await current_device().settings({"volume": int((volume_db + 100) * 2)})
    return {**result, "volume_db": volume_db}


@mcp.tool(annotations=WRITE)
async def luxsin_api_settings(
    settings: Annotated[
        dict[str, Annotated[int, Field(strict=True)]], Field(min_length=1)
    ],
) -> dict[str, bool]:
    """按当前机型 schema 传设备原始整数或枚举码。请先查询状态及依赖，取得授权后一次传齐，绝不自动联动。音量和 PEQ 选择使用专用工具。"""
    device = current_device()
    state = await device.read("syncData")
    properties = product_schema(state.get("device"))["syncData"]["properties"]
    for key, value in settings.items():
        field = properties.get(key)
        if (
            field is None
            or field.get("readOnly")
            or field.get("x-action") or field.get("type") != "integer"
            or key == "volume"
        ):
            raise ValueError(f"此工具不支持设置字段 {key}")
        try:
            Draft202012Validator(field).validate(value)
        except ValidationError as exc:
            raise ValueError(f"{key}: {exc.message}") from exc
    refs = {ref for _, ref, _ in dependencies(properties, settings)}
    required_state = refs - settings.keys()
    incomplete = any(
        type(state.get(k)) is not int or state[k] not in properties[k]["enum"]
        for k in required_state
    )
    linked = "virtual_room_enable" in properties and not settings.keys().isdisjoint(
        {"virtual_room_enable", "dsp_enable", "audio_enable", "fir_enable"}
    )
    if incomplete or (linked and processing_status(state) == "conflict"):
        refreshed = await device.read("syncData")
        if refreshed.get("device") != state["device"] or refreshed.get("mac") != state.get("mac"):
            raise ValueError("设备已变化，请重新读取设备状态")
        state = refreshed
    if "virtual_room_enable" in required_state and state.get("virtual_room_enable") is None:
        raise ValueError("设备未返回虚拟空间状态，无法确认是否可以开启普通音效，请检查设备固件版本")
    check_dependencies(properties, settings, state)
    if linked and processing_status({**state, **settings}) == "conflict":
        raise ValueError("音效状态冲突，请明确选择普通音效或虚拟空间，并核对 DSP 旁路状态")
    return await device.settings(settings)


@mcp.tool(annotations=READ)
async def luxsin_api_peq_list() -> dict[str, Any]:
    """读取 PEQ 快照、当前索引、开关和全部预设，将滤波器列表展开为 JSON 数组。10=ByPass，忽略对应 fc/gain/q；其他未知类型原样保留，不推测。"""
    state = await current_device().read("syncPeq")
    for preset in state.get("peq", []):
        if isinstance(preset.get("filters"), str):
            preset["filters"] = json.loads(preset["filters"])
    return state


@mcp.tool(annotations=WRITE)
async def luxsin_api_peq_select(
    index: Annotated[int, Field(ge=0, strict=True)],
) -> dict[str, bool]:
    """选择 PEQ 预设。索引从 0 开始，使用 luxsin_api_peq_list 查看顺序。"""
    device = current_device()
    state = await device.read("syncPeq")
    if index >= len(state.get("peq", [])):
        raise ValueError(f"PEQ 预设索引不存在：{index}")
    return await device.settings({"peqSelect": index})


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True))
async def luxsin_api_peq_save(preset: Preset) -> dict[str, bool]:
    """保存 PEQ 预设。同名预设会被覆盖，最多 10 个滤波频段。"""
    return await current_device().peq_command(
        "peqChange", preset.model_dump(exclude_none=True)
    )


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True))
async def luxsin_api_peq_remove(
    names: Annotated[list[str], Field(min_length=1)],
) -> dict[str, bool]:
    """按名称删除一个或多个 PEQ 预设。预设必须存在且可删除。"""
    device = current_device()
    state = await device.read("syncPeq")
    deletable = {
        preset["name"].strip()
        for preset in state.get("peq", [])
        if preset.get("canDel") == 1
    }
    names = list(dict.fromkeys(name.strip() for name in names))
    invalid = [name for name in names if not name or name not in deletable]
    if invalid:
        raise ValueError(f"PEQ 预设不存在或不可删除：{invalid}")
    return await device.peq_command("peqRemove", names)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
