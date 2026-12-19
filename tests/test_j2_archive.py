import json
import zipfile

import pytest

from determinagent.eval import j2_archive, screen


@pytest.fixture
def members():
    cfg = {**screen.PRESETS["screen-j2-1"], "arms": [], "limit": None, "retries": 2}
    runs, files = {}, {}
    ids = [c["id"] for c in screen.load_cases(cfg)]
    for tag in cfg["models"]:
        stem = screen.stem_for(tag, None)
        runs[stem] = {"label": tag}
        files[stem + ".jsonl"] = "\n".join(
            json.dumps(
                dict(
                    case_id=key,
                    system="ollama:" + tag,
                    prompt_version="v1/1.0.0",
                    response=dict(request_id=key, task="js_generation", status="rejected"),
                )
            )
            for key in ids
        )
    files[screen.MANIFEST] = json.dumps(
        dict(screen="screen-j2-1", settings=cfg, cases=27, commit=j2_archive.REVISION, status="complete", runs=runs)
    )
    return files


def check(tmp_path, members):
    path = tmp_path / "screen.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return j2_archive.verify(path)


def test_transfer(tmp_path, members):
    receipt = check(tmp_path, members)
    assert receipt["models"] == 6 and receipt["cases_per_model"] == 27
    assert len(receipt["sha256"]) == 64


@pytest.mark.parametrize("problem", ["model", "partial", "case", "identity", "status", "commit", "settings"])
def test_reject_unusable_screen(tmp_path, members, problem):
    key = next(iter(members))
    if problem == "model":
        del members[key]
    elif problem == "partial":
        members["extra.jsonl.partial"] = ""
    elif problem == "case":
        members[key] = members[key].replace("J2-P001", "J2-P002")
    elif problem == "identity":
        members[key] = members[key].replace("ollama:", "wrong:")
    else:
        metadata = json.loads(members[screen.MANIFEST])
        metadata[problem] = "changed"
        members[screen.MANIFEST] = json.dumps(metadata)
    with pytest.raises(ValueError):
        check(tmp_path, members)
