"""Check the transfer-day Kaggle J2 archive before reading any scores."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from . import challenge, screen

REVISION = "0951d08bbc3fc7e43fc06d6a4719784b9ad01496"
SCREEN = "screen-j2-1"


def verify(path: Path) -> dict:
    settings = {**screen.PRESETS[SCREEN], "arms": [], "limit": None, "retries": 2}
    cases = challenge.locked(Path(settings["golden"][0]), challenge.PILOT)["cases"]
    ids = {case["id"] for case in cases}
    models = {screen.stem_for(tag, None): tag for tag in settings["models"]}
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names) or any(name.endswith(".partial") for name in names):
            raise ValueError("Duplicate or unfinished archive member")
        if archive.testzip() is not None:
            raise ValueError("Archive failed CRC verification")
        if screen.MANIFEST not in names:
            raise ValueError("Missing screen manifest")
        manifest = json.loads(archive.read(screen.MANIFEST))
        expected = dict(screen=SCREEN, settings=settings, cases=len(ids), commit=REVISION, status="complete")
        for key, value in expected.items():
            if manifest.get(key) != value:
                raise ValueError(f"Unexpected manifest field: {key}")
        files = {name for name in names if name.endswith(".jsonl")}
        if files != {f"{stem}.jsonl" for stem in models} or set(manifest["runs"]) != models.keys():
            raise ValueError("Expected exactly six J2 runs")
        for stem, tag in models.items():
            if manifest["runs"][stem]["label"] != tag:
                raise ValueError(f"Wrong model label for {stem}")
            records = [json.loads(line) for line in archive.read(f"{stem}.jsonl").splitlines() if line.strip()]
            if len(records) != len(ids) or {r["case_id"] for r in records} != ids:
                raise ValueError(f"Missing, duplicate or foreign case in {stem}")
            for record in records:
                response = record["response"]
                if (
                    record["system"] != f"ollama:{tag}"
                    or record["prompt_version"] != "v1/1.0.0"
                    or response["request_id"] != record["case_id"]
                    or response["task"] != "js_generation"
                ):
                    raise ValueError(f"Wrong record provenance in {stem}")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {
        "sha256": digest,
        "commit": REVISION,
        "models": len(models),
        "cases_per_model": len(ids),
        "status": "verified",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(json.dumps(verify(parser.parse_args().archive), indent=2))
