import json
import os
from typing import Any

import httpx
from luxsin_mcp._common.crypto import decode_response, encoded_response

CGI = "/dev/info.cgi"
WRITE_RESPONSES = {"OK", "<html><body>Settings updated</body></html>"}


class Device:
    def __init__(self, address: str | None = None) -> None:
        if address is None:
            address = os.getenv("LUXSIN_DEVICE_URL", "")
        if not address:
            raise ValueError(
                "请提供设备 IP 调用 luxsin_api_connect，或设置 LUXSIN_DEVICE_URL"
            )
        try:
            url = httpx.URL(address)
        except httpx.InvalidURL as exc:
            raise ValueError("LUXSIN_DEVICE_URL 不是有效的 URL") from exc
        if (
            url.scheme not in {"http", "https"}
            or not url.host
            or url.path != "/"
            or url.query
            or url.fragment
            or url.username
            or url.password
        ):
            raise ValueError("请设置 LUXSIN_DEVICE_URL，如 http://192.168.9.130")
        self.url = url

    async def request(self, method: str, path: str, **kwargs: Any) -> str:
        async with httpx.AsyncClient(
            base_url=self.url, timeout=5, trust_env=False
        ) as client:
            try:
                response = await client.request(method, path, **kwargs)
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise ValueError(
                    f"设备接口 {path} 返回 HTTP {exc.response.status_code}"
                ) from exc
            except httpx.RequestError as exc:
                raise ValueError(f"访问设备接口 {path} 失败：{exc}") from exc
        return response.text.strip()

    async def read(self, action: str) -> dict[str, Any]:
        body = await self.request("GET", CGI, params={"action": action})
        try:
            data = (
                json.loads(body)
                if body.startswith(("{", "["))
                else decode_response(body)
            )
        except ValueError as exc:
            raise ValueError(f"{action} 返回了无法解析的设备数据") from exc
        if not isinstance(data, dict):
            raise TypeError(f"{action} 应返回 JSON 对象")
        return data

    async def write(self, method: str, path: str, **kwargs: Any) -> dict[str, bool]:
        body = await self.request(method, path, **kwargs)
        if body not in WRITE_RESPONSES:
            raise ValueError("设备未返回预期的写入确认，请读取设备状态核对结果")
        return {"ok": True}

    async def settings(self, values: dict[str, int]) -> dict[str, bool]:
        return await self.write("GET", CGI, params={"action": "setting", **values})

    async def peq_command(self, command: str, value: Any) -> dict[str, bool]:
        return await self.write(
            "POST", CGI, data={"json": encoded_response({command: value})}
        )
