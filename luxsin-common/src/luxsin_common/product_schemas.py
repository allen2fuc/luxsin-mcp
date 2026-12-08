import json
import sys
from functools import cache
from pathlib import Path

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, create_model

@cache
def load_schema(name: str) -> dict:
    checkout = Path(__file__).resolve().parents[2] / "static" / "schemas"
    file = checkout / f"{name}.json"
    if not file.is_file():
        file = Path(sys.prefix) / "schemas" / f"{name}.json"
    return json.loads(file.read_text(encoding="utf-8"))


class SyncDataBase(BaseModel):
    model_config = ConfigDict(extra="allow")

class SyncPeqBase(BaseModel):
    model_config = ConfigDict(extra="allow")

def inject_fields(
    base_model: type[BaseModel],
    fields: dict[str, tuple[Any, Any]],
) -> type[BaseModel]:
    return create_model(
        f"Dynamic{base_model.__name__}",
        __base__=base_model,
        **fields,
    )

def build_dynamic_model(schema_type: str, schema: dict, base_model: type[BaseModel]) -> type[BaseModel]:
    properties = schema[schema_type]["properties"]
    required = schema[schema_type].get("required", [])

    fields = {}

    property_mapping = {
        "maximum": "le",
        "minimum": "ge",
        "default": "default",
        "description": "description"
    }

    type_mapping = {
        "integer": int,
        "number": float,
        "boolean": bool,
        "string": str,
        "array": list,
        "object": dict,
    }

    for key, value in properties.items():

        # 1. 获取字段类型
        if "enum" in value:
            field_type = Literal[*value["enum"]]
        else:
            field_type = type_mapping.get(value["type"], Any)

        # 2. 获取 Field 参数
        field_kwargs = {
            target: value[source]
            for source, target in property_mapping.items()
            if source in value
        }

        # 3. 必填字段和非必填字段
        if key in required:
            field_default = ...
        else:
            field_type = field_type | None
            field_default = value.get("default", None)

        fields[key] = (
            field_type,
            Field(default=field_default, **{
                k: v for k, v in field_kwargs.items()
                if k != "default"
            }),
        )

    return inject_fields(base_model, fields)



SyncDataX8 = build_dynamic_model("syncData", load_schema("Luxsin-X8"), SyncDataBase)
SyncDataX9 = build_dynamic_model("syncData",load_schema("Luxsin-X9"), SyncDataBase)
SyncDataB9 = build_dynamic_model("syncData",load_schema("Luxsin-B9"), SyncDataBase)
SyncDataBD9 = build_dynamic_model("syncData",load_schema("Luxsin-BD9"), SyncDataBase)
SyncDataBH9 = build_dynamic_model("syncData",load_schema("Luxsin-BH9"), SyncDataBase)
SyncPeq = build_dynamic_model("syncPeq",load_schema("SyncPeq"), SyncPeqBase)