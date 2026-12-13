from __future__ import annotations

from typing import TypeVar

from flask import request
from pydantic import BaseModel

from app.utils.errors import ApiError

Schema = TypeVar("Schema", bound=BaseModel)


def parse_body(schema: type[Schema]) -> Schema:
    return schema.model_validate(request.get_json(silent=True) or {})


def int_arg(name: str, default: int, maximum: int) -> int:
    raw = request.args.get(name, "")
    if not raw:
        return default
    if not raw.isdigit() or not 1 <= int(raw) <= maximum:
        raise ApiError("VALIDATION_ERROR", f"{name} must be between 1 and {maximum}.", 422)
    return int(raw)
