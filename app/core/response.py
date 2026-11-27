from typing import Any


def success_response(message: str, data: Any = None) -> dict:
    payload = {"success": True, "message": message}
    if data is not None:
        payload["data"] = data
    return payload


def error_response(message: str, error_code: str, **extra: Any) -> dict:
    payload = {"success": False, "message": message, "error_code": error_code}
    payload.update(extra)
    return payload
