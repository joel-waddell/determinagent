"""Verify the private J2 reserve against the frozen pilot, without scoring candidates."""

import argparse
import hashlib
from copy import deepcopy
from pathlib import Path

import yaml

from .. import contracts, sandbox
from ..golden import to_request
from .score import js_tests

PILOT = "9eb9a2d2c0483b07133bdb25d1657cd90a9dc544c583a2fcd54cca0448b9b0d2"
RESERVE = "3996484ac474da34a974ab8ad1536f341e8a989c4147ca35e1d1599facf57963"


def locked(path, digest):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unexpected SHA-256 for {path}")
    return yaml.safe_load(raw)


def strengthen(cases, reserve):
    """Return scorer-only copies. Never put these tests in the visible spec."""
    if list(reserve) != [c["id"] for c in cases]:
        raise ValueError("Reserve must cover the exact ordered pilot")
    result = deepcopy(cases)
    jobs = []
    for case in result:
        key = case["id"]
        expected = case["expected"]
        test = reserve[key]
        if contracts.validate("request", to_request(case)):
            raise ValueError(f"Invalid pilot request {key}")
        if expected["behavior"] == "ask":
            if test != "ask" or not expected["open_questions"]:
                raise ValueError(f"Missing clarification control {key}")
            continue
        if not isinstance(test, dict) or any(
            t.get("args") == test["args"] if "args" in test else t.get("code") == test.get("code")
            for t in js_tests(case)
        ):
            raise ValueError(f"Missing or repeated edge input {key}")
        edge = {"name": f"reserve {key}", **test}
        expected["hidden_tests"].append(edge)
        jobs.append({"code": expected["reference_solution"], "spec": case["input"]["spec"], "tests": [edge]})
    for job, report in zip(jobs, sandbox.execute_many(jobs), strict=True):
        if len(report["tests"]) != 1 or not sandbox.accepted(report):
            raise ValueError(f"Reference failed {job['tests'][0]['name']}")
    return result


def load(path):
    cases = locked(Path("golden/v1/j2-pilot.yaml"), PILOT)["cases"]
    return strengthen(cases, locked(path, RESERVE))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reserve", type=Path)
    batch = load(parser.parse_args().reserve)
    asks = sum(c["expected"]["behavior"] == "ask" for c in batch)
    print(f"Verified {len(batch) - asks} edge inputs and {asks} clarification controls")
