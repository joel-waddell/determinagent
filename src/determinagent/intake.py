"""Thin bridge to the demo's JavaScript declared-choice intake gate."""

import json
import subprocess
from typing import Any

from . import sandbox


def _call(payload: dict[str, Any]) -> Any:
    try:
        encoded = json.dumps(payload, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("Intake requires finite JSON data") from exc
    try:
        process = subprocess.run(
            [sandbox._node(), str(sandbox.js_root() / "js" / "bin" / "trial-intake.js")],
            input=encoded,
            capture_output=True,
            text=True,
            timeout=20,
            cwd=sandbox.js_root(),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise sandbox.SandboxUnavailable("The JavaScript intake gate could not run") from exc
    if process.returncode:
        raise sandbox.SandboxUnavailable("The JavaScript intake gate did not return an assessment")
    try:
        return json.loads(process.stdout)
    except ValueError as exc:
        raise sandbox.SandboxUnavailable("The JavaScript intake gate returned invalid JSON") from exc


def validate_plan(plan: Any) -> list[str]:
    """Return declaration errors. This checks form, not semantic completeness."""
    return _call({"operation": "validate", "plan": plan})


def assess(request: Any, plan: Any) -> dict[str, Any]:
    """Pause for caller-declared choices before the demo invokes generation."""
    if plan is None:
        return {"status": "ready", "reason": None, "answered": []}
    return _call({"request": request, "plan": plan})
