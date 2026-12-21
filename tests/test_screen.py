"""The headless screen runner (determinagent.eval.screen): resume, zip layout and scoring."""

import json
import os
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from determinagent.eval import screen
from determinagent.models import FakeAdapter

ROOT = Path(__file__).parent.parent


@pytest.mark.parametrize("available", [True, False])
def test_ollama_setup_checks_zstd(monkeypatch, available):
    calls = []
    monkeypatch.setattr(screen, "ollama_up", lambda: False)
    monkeypatch.setattr(screen.shutil, "which", lambda tool: tool if tool == "zstd" and available else None)

    def run(command):
        calls.append(command)
        return 1

    monkeypatch.setattr(screen, "_sh", run)
    with pytest.raises(SystemExit, match="ollama install failed" if available else "zstd unavailable"):
        screen.ensure_ollama(True)
    if available:
        assert calls[0].startswith("curl ")
    else:
        assert calls == ["apt-get update -qq", "apt-get install -y --no-install-recommends zstd"]


class Stop(Exception):
    """Stands in for a session that stops mid-run."""


def _cfg(**kw):
    cfg = {
        "screen": "test",
        "golden": ["golden/v1/pilot.yaml"],
        "tasks": ["gherkin_requirements"],
        "models": ["qwen3:8b"],
        "arms": ["A", "B"],
        "limit": 4,
        "retries": 0,
    }
    return {**cfg, **kw}


def _adapter(stop_after=None, counter=None):
    def reply(system, messages):
        if counter is not None:
            counter.append(1)
            if stop_after is not None and len(counter) > stop_after:
                return Stop()
        return "not json"

    return lambda model: FakeAdapter(iter(lambda: reply, None), name=f"ollama:{model}")


@pytest.fixture
def repo(monkeypatch):
    monkeypatch.chdir(ROOT)


def test_run_resumes_mid_arm_and_zips_runs(repo, tmp_path):
    runs, zp = tmp_path / "runs", tmp_path / "determinagent-test.zip"
    calls = []
    with pytest.raises(Stop):
        screen.run_screen(_cfg(), runs, zp, adapter_for=_adapter(stop_after=6, counter=calls), pull_models=False)
    # Arm A (4 cases) finished and was zipped; arm B stopped after 2 cases.
    assert (runs / "qwen3_8b-arm-A.jsonl").exists()
    assert len((runs / "qwen3_8b-arm-B.jsonl.partial").read_text().splitlines()) == 2
    with zipfile.ZipFile(zp) as z:
        assert "qwen3_8b-arm-A.jsonl" in z.namelist()
        # The zip is current to the last finished case, so the stopped arm's cases are in it too.
        assert len(z.read("qwen3_8b-arm-B.jsonl.partial").decode().splitlines()) == 2

    calls2 = []
    rows = screen.run_screen(_cfg(), runs, zp, adapter_for=_adapter(counter=calls2), pull_models=False)
    assert len(calls2) == 2  # only the two cases arm B had not run
    assert not list(runs.glob("*.partial"))
    with zipfile.ZipFile(zp) as z:
        names = set(z.namelist())
    assert names == {"qwen3_8b-arm-A.jsonl", "qwen3_8b-arm-B.jsonl", "summary.csv", screen.MANIFEST}
    recs = [json.loads(x) for x in (runs / "qwen3_8b-arm-B.jsonl").read_text().splitlines()]
    assert [r["case_id"] for r in recs] == [c["id"] for c in screen.load_cases(_cfg())]
    assert {r["arm"] for r in recs} == {"B"}
    assert [r["model"] for r in rows] == ["qwen3:8b arm A", "qwen3:8b arm B"]
    manifest = json.loads((runs / screen.MANIFEST).read_text())
    assert manifest["status"] == "complete" and manifest["settings"]["arms"] == ["A", "B"]
    header = (runs / "summary.csv").read_text().splitlines()[0]
    assert header.split(",") == screen.SUMMARY_FIELDS


def test_cut_off_line_runs_again(repo, tmp_path):
    runs, zp = tmp_path / "runs", tmp_path / "z.zip"
    runs.mkdir()
    cases = screen.load_cases(_cfg(arms=[]))
    first = json.dumps({"case_id": cases[0]["id"], "latency_ms": 0, "response": {}})
    (runs / "qwen3_8b.jsonl.partial").write_text(first + "\n" + '{"case_id": "T3-P0')
    calls = []
    screen.run_screen(_cfg(arms=[]), runs, zp, adapter_for=_adapter(counter=calls), pull_models=False)
    assert len(calls) == len(cases) - 1


def test_score_zip_pairs_arms(repo, tmp_path):
    runs, zp = tmp_path / "runs", tmp_path / "determinagent-test.zip"
    screen.run_screen(_cfg(), runs, zp, adapter_for=_adapter(), pull_models=False)
    rep = screen.score_zip(zp)
    assert set(rep["runs"]) == {"qwen3_8b-arm-A", "qwen3_8b-arm-B"}
    t3 = rep["runs"]["qwen3_8b-arm-A"]["tasks"]["gherkin_requirements"]
    assert t3["all"]["cases"] == 4 and t3["all"]["task_success"] == 0
    pair = next(p for p in rep["pairs"] if p["measure"] == "success")
    assert (pair["a_only"], pair["b_only"], pair["p_mcnemar"]) == (0, 0, 1.0)
    assert "Paired arms" in screen.report_md(rep)


def test_mcnemar_exact():
    assert screen.mcnemar_exact(0, 0) == 1.0
    assert screen.mcnemar_exact(0, 6) == pytest.approx(2 / 64)
    assert screen.mcnemar_exact(2, 8) == pytest.approx(0.109375)


def test_presets_resolve_and_override():
    import argparse

    a = argparse.Namespace(screen="r1", golden=None, tasks=None, models="qwen3:14b", arms="C,D", limit=None, retries=2)
    cfg = screen.resolve(a)
    assert cfg["models"] == ["qwen3:14b"] and cfg["arms"] == ["C", "D"] and cfg["tasks"] == ["gherkin_requirements"]
    with pytest.raises(SystemExit):
        screen.resolve(argparse.Namespace(screen="nope", golden=None, tasks=None, models=None, arms=None))


def test_cut_off_first_line_is_not_appended_to(repo, tmp_path):
    runs, zp = tmp_path / "runs", tmp_path / "z.zip"
    runs.mkdir()
    cases = screen.load_cases(_cfg(arms=[]))
    partial = runs / "qwen3_8b.jsonl.partial"
    partial.write_text('{"case_id": "T3-P0')
    calls = []
    with pytest.raises(Stop):
        screen.run_screen(_cfg(arms=[]), runs, zp, adapter_for=_adapter(stop_after=2, counter=calls), pull_models=False)
    assert len(screen._read_jsonl(partial)) == 2
    calls2 = []
    screen.run_screen(_cfg(arms=[]), runs, zp, adapter_for=_adapter(counter=calls2), pull_models=False)
    assert len(calls2) == len(cases) - 2


def test_screen_allows_600s_per_model_call_and_records_it(repo, tmp_path, monkeypatch):
    # A T4 needs more than the adapter's 120 s default for Qwen3 8B; a timeout would score as a failure.
    monkeypatch.delenv("DETERMINAGENT_TIMEOUT_S", raising=False)
    runs, zp = tmp_path / "runs", tmp_path / "determinagent-test.zip"
    screen.run_screen(_cfg(arms=[]), runs, zp, adapter_for=_adapter(), pull_models=False)
    assert os.environ["DETERMINAGENT_TIMEOUT_S"] == "600"
    assert json.loads((runs / screen.MANIFEST).read_text())["model_timeout_s"] == 600
    monkeypatch.setenv("DETERMINAGENT_TIMEOUT_S", "900")
    runs2 = tmp_path / "runs2"
    screen.run_screen(_cfg(arms=[]), runs2, tmp_path / "z2.zip", adapter_for=_adapter(), pull_models=False)
    assert json.loads((runs2 / screen.MANIFEST).read_text())["model_timeout_s"] == 900


def test_deadline_stops_cleanly_and_a_new_session_resumes_from_the_zip(repo, tmp_path, monkeypatch):
    runs, zp = tmp_path / "runs", tmp_path / "z.zip"
    calls = []
    # A deadline already past: nothing runs, and the zip and manifest say the run stopped.
    screen.run_screen(_cfg(), runs, zp, adapter_for=_adapter(counter=calls), pull_models=False, deadline=0)
    assert calls == []
    assert json.loads((runs / screen.MANIFEST).read_text())["status"].startswith("stopped")

    # Stop mid-arm A: the deadline passes after the second case.
    runs2 = tmp_path / "runs2"
    calls2 = []
    real_time = screen.time
    monkeypatch.setattr(screen, "time", SimpleNamespace(time=lambda: 0 if len(calls2) < 2 else 10**12))
    screen.run_screen(_cfg(), runs2, zp, adapter_for=_adapter(counter=calls2), pull_models=False, deadline=1)
    monkeypatch.setattr(screen, "time", real_time)
    assert len(calls2) == 2
    with zipfile.ZipFile(zp) as z:
        names = set(z.namelist())
    assert "qwen3_8b-arm-A.jsonl.partial" in names and "qwen3_8b-arm-A.jsonl" not in names
    m = json.loads(zipfile.ZipFile(zp).read(screen.MANIFEST))
    assert m["status"].startswith("stopped")

    # A new session (fresh runs/) seeded from that zip runs only the cases left.
    runs3 = tmp_path / "runs3"
    copied = screen.seed_runs(runs3, zp, "test")
    assert "qwen3_8b-arm-A.jsonl.partial" in copied
    calls3 = []
    screen.run_screen(_cfg(), runs3, tmp_path / "z3.zip", adapter_for=_adapter(counter=calls3), pull_models=False)
    assert len(calls3) == 2 + 4  # the two cases left of arm A, then all of arm B
    assert json.loads((runs3 / screen.MANIFEST).read_text())["status"] == "complete"


def test_seed_runs_skips_another_screen_and_keeps_existing_files(repo, tmp_path):
    runs, zp = tmp_path / "runs", tmp_path / "z.zip"
    screen.run_screen(_cfg(), runs, zp, adapter_for=_adapter(), pull_models=False)
    assert screen.seed_runs(tmp_path / "other", zp, "r1") == []
    target = tmp_path / "target"
    target.mkdir()
    (target / "qwen3_8b-arm-A.jsonl").write_text("mine\n")
    copied = screen.seed_runs(target, zp, "test")
    assert "qwen3_8b-arm-A.jsonl" not in copied and "qwen3_8b-arm-B.jsonl" in copied
    assert "summary.csv" not in copied
    assert (target / "qwen3_8b-arm-A.jsonl").read_text() == "mine\n"
    # An unpacked folder works the same way.
    assert "qwen3_8b-arm-A.jsonl" in screen.seed_runs(tmp_path / "from-dir", runs, "test")


@pytest.mark.parametrize(
    ("tag", "model", "old", "new"),
    [("t1", "qwen3:14b", "1.4.0", "1.5.0"), ("t2", "qwen3:8b", "1.0.0", "1.1.0")],
)
def test_rulespeak_dev_screen(repo, tmp_path, tag, model, old, new):
    from determinagent import prompts
    from determinagent.eval.runner import prepare

    name = f"screen-11-{tag}"
    cfg = screen.resolve(
        SimpleNamespace(screen=name, golden=None, tasks=None, models=None, arms=None, limit=None, retries=0)
    )
    assert cfg["models"] == [model]
    cases = screen.load_cases(cfg)
    assert cases and all(c["split"] == "dev" and c["id"].startswith(tag.upper() + "-") for c in cases)
    assert prompts.load(cases[0]["task"], variant=old).version == f"v1/{old}"
    assert all(prepare(c)[2].version == f"v1/{new}" for c in cases)

    cfg["limit"] = 2
    zp = tmp_path / "dev.zip"
    screen.run_screen(cfg, tmp_path / "runs", zp, adapter_for=_adapter(), pull_models=False)
    report = screen.score_zip(zp)
    assert report["manifest"]["settings"]["splits"] == ["dev"]
    assert next(iter(report["runs"].values()))["records"] == 2
    screen.run_screen(cfg, tmp_path / "runs", zp, adapter_for=_adapter(), pull_models=False)
    out = next((tmp_path / "runs").glob("*.jsonl"))
    out.write_text(json.dumps({"case_id": "unrelated"}) + "\n")
    with pytest.raises(ValueError, match="separate runs directory"):
        screen.run_screen(cfg, tmp_path / "runs", zp, adapter_for=_adapter(), pull_models=False)


@pytest.mark.parametrize("suffix", [".jsonl", ".jsonl.partial"])
def test_j2_resume_refuses_old_prompt_before_manifest_write(repo, tmp_path, suffix):
    runs = tmp_path / "runs"
    runs.mkdir()
    old = runs / ("qwen3_8b" + suffix)
    old.write_text(json.dumps({"case_id": "J2-P001", "prompt_version": "v1/1.0.0"}) + "\n")
    manifest = runs / screen.MANIFEST
    manifest.write_text("original manifest")
    cfg = _cfg(golden=["golden/v1/j2-pilot.yaml"], tasks=["js_generation"], arms=[])
    with pytest.raises(ValueError, match="fresh runs directory"):
        screen.run_screen(
            cfg, runs, tmp_path / "out.zip", adapter_for=lambda _: pytest.fail("no calls"), pull_models=False
        )
    assert manifest.read_text() == "original manifest"
    assert "v1/1.0.0" in old.read_text()
