"""Offline receipt identity checks; synthetic adapters never call models."""

from copy import deepcopy

import pytest

from determinagent import demo
from determinagent.eval import comparison


@pytest.mark.parametrize("change", ["policy", "retry_budget", "request"])
def test_attempt_identity_prevents_reissuing_changed_calls(tmp_path, change):
    request, backend = demo.fixture("draft")
    case = demo.as_case(request)
    original = comparison.attempt(case, tmp_path, backend, retries=1)
    replay = comparison.attempt(case, tmp_path, backend, retries=1)
    assert replay == original and len(backend.calls) == 1
    options = {"retries": 1, "generation_mode": "auto"}
    if change == "policy":
        options["generation_mode"] = "implement"
    elif change == "retry_budget":
        options["retries"] = 0
    else:
        case = deepcopy(case)
        case["input"]["spec"]["behavior"] = "Return three times x."
    with pytest.raises(ValueError, match="changed"):
        comparison.attempt(case, tmp_path, backend, **options)
    assert len(backend.calls) == 1


def test_unversioned_receipts_require_fresh_run_without_overwriting(tmp_path):
    request, backend = demo.fixture("draft")
    old = tmp_path / "historical.request.json"
    old.write_text('{"historical": true}')
    with pytest.raises(ValueError, match="fresh run"):
        comparison.attempt(demo.as_case(request), tmp_path, backend)
    assert not backend.calls and old.read_text() == '{"historical": true}'
    assert list(tmp_path.iterdir()) == [old]
