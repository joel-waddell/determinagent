"""Summarize saved J2 failure evidence without model calls or modifying the archive.

Usage: python tools/golden/j2_diagnose.py SCREEN.zip
Outputs metadata and case IDs only, never generated code or reasoning text.
"""

import argparse
import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path


def diagnose(path):
    result = {"archive_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "models": {}}
    with zipfile.ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith(".jsonl"):
                continue
            records = [json.loads(line) for line in archive.read(name).splitlines() if line.strip()]
            flags = {
                key: []
                for key in ("unterminated_json", "empty_answer", "all_attempts_at_4096_tokens", "mixed_code_questions")
            }
            statuses = Counter()
            for rec in records:
                resp = rec["response"]
                statuses[resp.get("reason_code", resp["status"])] += 1
                if any("Unterminated string" in p for p in rec.get("problems", [])):
                    flags["unterminated_json"].append(rec["case_id"])
                if "last_reply" in rec and not rec["last_reply"].strip():
                    flags["empty_answer"].append(rec["case_id"])
                if rec.get("attempts", 0) > 0 and rec.get("output_tokens") == 4096 * rec["attempts"]:
                    flags["all_attempts_at_4096_tokens"].append(rec["case_id"])
                out = resp.get("output", {})
                if out.get("module") and out.get("questions"):
                    flags["mixed_code_questions"].append(rec["case_id"])
            result["models"][name] = {"records": len(records), "statuses": dict(statuses), **flags}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(json.dumps(diagnose(parser.parse_args().archive), indent=2))
