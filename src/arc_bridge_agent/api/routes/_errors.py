from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import HTTPException
from pydantic import ValidationError

from arc_bridge_agent.services.agent_service import ConflictError


def handle_service_call(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Resource not found: {exc.args[0]}") from exc
    except ConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    except ValueError as exc:
        if str(exc).startswith("Unknown playbook"):
            status_code = 400
        elif str(exc) == "gate_already_resolved":
            status_code = 409
        else:
            status_code = 422
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
