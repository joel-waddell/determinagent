"""Run a model over golden cases and write an eval run (Phase 0.4).

For each case the runner builds the v1 request, renders the task prompt, asks
the adapter for a schema-constrained reply and validates it. Validation is
deterministic: the reply must match the task's reply schema, and what it
claims must pass the same checkers the scorer uses (RuleSpeak for generated
statements, the Gherkin profile and criterion coverage for features). A
failing reply is sent back with the checker's findings, up to ``retries``
times. The model never decides anything a checker can decide:

* generation: ``guidance_type`` and ``template_id`` come from the checker;
* validation: the checker runs first, its findings are the evidence in the
  prompt and the findings in the output; the model settles only the form
  verdict;
* Gherkin: conformance is the profile's verdict, not the model's.
* JavaScript (J2): the module is linted and run in the 0.8 sandbox against
  the spec's visible examples. Lint errors, failing examples and violations
  are the retry feedback. Hidden tests are never run here, so nothing about
  them reaches the model; the scorer runs them.

Records follow docs/evaluation.md, so ``score`` and ``compare`` read them.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Iterable
from copy import deepcopy
from importlib import resources
from typing import Any

import jsonschema

from .. import contracts, expectations, prompts, sandbox
from ..conformance import gherkin, rulespeak
from ..golden import to_request
from ..models import Adapter, ModelError
from . import arms, scenario_checks
from .baselines import TS, _route

_STR_LIST = {"type": "array", "items": {"type": "string"}}
_QUESTIONS = {
    "type": "array",
    "items": {
        "type": "object",
        "additionalProperties": False,
        "required": ["text", "alternatives"],
        "properties": {"text": {"type": "string"}, "alternatives": _STR_LIST},
    },
}

# The fixed ambiguity checklist for generation (prompt 1.4.0). The model
# answers each item with the intent's own words and open true or false; the
# runner, not the model, decides ask or draft: any open item means ask.
AMBIGUITY: dict[str, str] = {
    "binding": "A word such as should, ought or is expected to leaves it unclear whether this is required "
    "or only advised.",
    "amount": "A size, amount, speed or importance has no number: heavy, soon, many, significant.",
    "period": "A period or count has no fixed start or window: this quarter (calendar or rolling?), every 6 "
    "months (from when?), 3 times (over what window?).",
    "either_or": "Either ... or, or a plain or, could mean exactly one or at least one.",
    "scope": "What happens, to what, for how long, or what an exception covers is not stated: restrict, "
    "review, unless approved.",
}

# The only words that leave it open whether guidance binds. Must, need,
# can't, only, may and need not are settled (screen 5: Qwen3 8B flagged them).
_SOFT = re.compile(r"\b(should|ought|expected to|supposed to)\b", re.IGNORECASE)

# What the model is asked to return. Smaller than the v1 output contract:
# fields a checker can fill are left out, and every field is required so
# strict constrained decoding accepts the schema.
REPLY_SCHEMAS: dict[str, dict[str, Any]] = {
    "rulespeak_generation": {
        "type": "object",
        "additionalProperties": False,
        # The checklist comes first, so the model weighs what is open before it drafts.
        "required": ["ambiguity", "statements", "questions", "vocabulary_proposals"],
        "properties": {
            "ambiguity": {
                "type": "object",
                "additionalProperties": False,
                "required": list(AMBIGUITY),
                "properties": {
                    k: {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["words", "open"],
                        "properties": {"words": {"type": "string"}, "open": {"type": "boolean"}},
                        "description": d,
                    }
                    for k, d in AMBIGUITY.items()
                },
            },
            "statements": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["text", "assumptions", "trace"],
                    "properties": {
                        "text": {"type": "string"},
                        "assumptions": _STR_LIST,
                        "trace": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["claim", "rs_refs", "application"],
                                "properties": {
                                    "claim": {"type": "string"},
                                    "rs_refs": _STR_LIST,
                                    "application": {"type": "string"},
                                },
                            },
                        },
                    },
                },
            },
            "questions": _QUESTIONS,
            "vocabulary_proposals": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["term", "definition", "rationale"],
                    "properties": {
                        "term": {"type": "string"},
                        "definition": {"type": "string"},
                        "rationale": {"type": "string"},
                    },
                },
            },
        },
    },
    "rulespeak_validation": {
        "type": "object",
        "additionalProperties": False,
        "required": ["form", "rationale", "rs_refs", "questions"],
        "properties": {
            "form": {"type": "string", "enum": ["conforms", "needs_revision", "undetermined"]},
            "rationale": {"type": "string"},
            "rs_refs": _STR_LIST,
            "questions": _QUESTIONS,
        },
    },
    # The model fills in the parts of the feature; the runner writes the Gherkin
    # text, so keywords, indentation and tables are right by construction.
    "gherkin_requirements": {
        "type": "object",
        "additionalProperties": False,
        "required": ["feature_name", "scenarios", "questions"],
        "properties": {
            "feature_name": {"type": "string", "description": "The feature's name, or an empty string when asking."},
            "scenarios": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["name", "criteria", "steps", "examples"],
                    "properties": {
                        "name": {"type": "string"},
                        "criteria": {
                            "type": "array",
                            "items": {"type": "integer"},
                            "description": "Numbers of the acceptance criteria this scenario tests, from 0.",
                        },
                        "steps": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["keyword", "text"],
                                "properties": {
                                    "keyword": {"enum": ["Given", "When", "Then", "And", "But"]},
                                    "text": {"type": "string"},
                                },
                            },
                        },
                        "examples": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["columns", "rows"],
                            "description": "Only for a Scenario Outline; otherwise no columns and no rows.",
                            "properties": {
                                "columns": _STR_LIST,
                                "rows": {"type": "array", "items": _STR_LIST},
                            },
                        },
                    },
                },
            },
            "questions": _QUESTIONS,
        },
    },
    "js_generation": {
        "type": "object",
        "additionalProperties": False,
        "required": ["code", "assumptions", "questions"],
        "properties": {
            "code": {"type": "string", "description": "The whole ES module, or an empty string when asking."},
            "assumptions": _STR_LIST,
            "questions": _QUESTIONS,
        },
    },
}

# Prompt and reply protocol versions travel together. Archived J2 prompts keep
# the original three-field reply contract; current J2 requires visible evidence.
LEGACY_J2_REPLY_SCHEMA = REPLY_SCHEMAS["js_generation"]
EVIDENCE_J2_REPLY_SCHEMA = json.loads(
    resources.files("determinagent.spec").joinpath("j2-clarification-reply.schema.json").read_text(encoding="utf-8")
)
REPLY_SCHEMAS["js_generation"] = deepcopy(EVIDENCE_J2_REPLY_SCHEMA)
REPLY_SCHEMAS["js_generation"]["$id"] = "urn:determinagent:j2-clarification-reply:1.3.0"


def reply_schema(
    task: str,
    prompt_version: str,
    request: dict[str, Any] | None = None,
    *,
    generation_mode: str = "auto",
) -> dict[str, Any]:
    """Select the internal reply contract for an exact rendered prompt version."""
    if generation_mode not in {"auto", "implement"}:
        raise ValueError("generation_mode must be auto or implement")
    if generation_mode != "auto" and (task != "js_generation" or prompt_version != "v1/1.3.0"):
        raise ValueError("implementation mode requires current J2 prompt v1/1.3.0")
    if task != "js_generation":
        return REPLY_SCHEMAS[task]
    if prompt_version in {"v1/1.0.0", "v1/1.1.0"}:
        return LEGACY_J2_REPLY_SCHEMA
    if prompt_version == "v1/1.2.0":
        return EVIDENCE_J2_REPLY_SCHEMA
    if prompt_version == "v1/1.3.0":
        schema = deepcopy(REPLY_SCHEMAS[task])
        if request is not None:
            paths = [source["path"] for source in prompts.js_sources(request)]
            if not paths:
                raise ValueError("J2 generation requires at least one visible source field")
            schema["$defs"]["source"]["properties"]["path"]["enum"] = paths
        if generation_mode == "implement":
            decision = schema["properties"]["decision"]["properties"]
            decision["mode"]["enum"] = ["implement"]
            decision["open"]["maxItems"] = 0
            schema["properties"]["questions"]["maxItems"] = 0
        return schema
    raise ValueError(f"unsupported J2 prompt/reply protocol {prompt_version!r}")


# Visible-example reports, keyed by (code, spec), so a reply is run once.
_JS_REPORTS: dict[tuple[str, str], dict[str, Any]] = {}


def _visible_report(code: str, spec: dict[str, Any]) -> dict[str, Any]:
    key = (code, json.dumps(spec, sort_keys=True))
    if key not in _JS_REPORTS:
        if len(_JS_REPORTS) > 256:
            _JS_REPORTS.clear()
        _JS_REPORTS[key] = sandbox.execute(code, spec=spec, tests=sandbox.tests_from_spec(spec))
    return _JS_REPORTS[key]


def _js_problems(report: dict[str, Any]) -> list[str]:
    out = []
    if not report["parsed"]:
        f = report["lint"][0] if report["lint"] else None
        where = f" (line {f['range']['start_line']}: {f['message']})" if f else ""
        return [f"the module does not parse{where}"]
    for f in sandbox.lint_errors(report):
        out.append(f"line {f['range']['start_line']}: {f['code']} {f['message']}")
    for t in report["tests"]:
        if t["status"] != "pass":
            out.append(f"{t['name']} {t['status']}: {t.get('message', '')}".rstrip(": "))
    for v in report["violations"]:
        out.append(f"the sandbox blocked a {v} attempt; use only the ECMAScript built-ins")
    return out


def _js_repair_evidence(request, reply, problems, generation_mode, diagnostic):
    """Use only already-run visible checks; never execute a rejected reply here."""
    failures = []
    spec = request["payload"]["spec"]
    code = reply.get("code") if isinstance(reply, dict) else None
    report = _JS_REPORTS.get((code, json.dumps(spec, sort_keys=True))) if isinstance(code, str) else None
    if report and set(problems).intersection(_js_problems(report)):
        by_name = {test["name"]: test for test in sandbox.tests_from_spec(spec)}
        for result in report["tests"]:
            test = by_name.get(result["name"])
            if test is not None and result["status"] != "pass":
                failures.append(
                    {
                        "name": test["name"],
                        "args": test["args"],
                        "expected": {key: test[key] for key in ("returns", "throws") if key in test},
                        "report": result,
                    }
                )
    return {
        "generation_mode": generation_mode,
        "sources": prompts.js_sources(request),
        "failed_examples": failures,
        "previous_attempt": {
            key: diagnostic[key] for key in ("attempt", "problems", "same_reply_as_previous", "repeated_problems")
        },
    }


def _module(code: str, spec: dict[str, Any]) -> dict[str, Any]:
    stem = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in spec["name"])[:61] or "module"
    return {"code": code, "filename": f"{stem}.js"}


def _questions(qs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for q in qs:
        item: dict[str, Any] = {"text": q["text"][:500]}
        alts = [a[:500] for a in q.get("alternatives", []) if a][:5]
        if alts:
            item["alternatives"] = alts
        out.append(item)
    return out


def _refs(refs: list[str]) -> list[str]:
    return list(dict.fromkeys(refs))


def _checker_evidence(r: rulespeak.RuleSpeakResult) -> str:
    d = r.to_dict()
    brief = {
        "outcome": d["outcome"],
        "template": None if d["template"] is None else {k: d["template"][k] for k in ("id", "name", "basis")},
        "findings": [{k: f[k] for k in ("code", "title", "kind", "disposition", "rs_refs")} for f in d["findings"]],
    }
    return json.dumps(brief, indent=2)


def _problems(
    task: str,
    reply: dict[str, Any],
    request: dict[str, Any],
    n_criteria: int | None = None,
    *,
    schema: dict[str, Any] | None = None,
) -> list[str]:
    """Deterministic checks on a parsed reply. An empty list means accept."""
    pay = request["payload"]
    schema = REPLY_SCHEMAS[task] if schema is None else schema
    errs = [e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(reply)]
    if errs:
        return [f"reply does not match the schema: {m}" for m in errs[:5]]
    bad_refs = {
        ref for st in reply.get("statements", []) for t in st["trace"] for ref in t["rs_refs"] if not _is_rs_ref(ref)
    } | {ref for ref in reply.get("rs_refs", []) if not _is_rs_ref(ref)}
    out = [f"unknown RS id {ref!r}; use ids like RS-04" for ref in sorted(bad_refs)]
    vocab = pay.get("vocabulary")
    if task == "rulespeak_generation":
        stmts, qs = reply["statements"], reply["questions"]
        if not stmts and not qs:
            out.append("return at least one statement or one question")
        open_ = _open_items(reply)
        intent = _norm(pay["intent"].get("free_text") or json.dumps(pay["intent"]))
        for k in open_:
            words = reply["ambiguity"][k]["words"].strip()
            if not words:
                out.append(f"ambiguity item {k!r} is open, so quote the words of the intent that make it open")
            elif _norm(words) not in intent:
                out.append(f"ambiguity item {k!r}: {words!r} is not in the intent; quote the intent's own words")
            elif k == "binding" and not _SOFT.search(_norm(words)):
                out.append(
                    f"binding: {words!r} is not should, ought or expected to, so it is clear; set binding open to false"
                )
        if open_ and stmts:
            out.append(
                f"you marked {', '.join(open_)} as open, so do not draft: return no statements and ask one "
                "question per open item, or set open to false if the intent does settle it"
            )
        if open_ and not qs:
            out.append("ask one question for each open ambiguity item")
        if not open_ and not stmts:
            out.append("no ambiguity item is open, so draft the statements instead of asking")
        proposed = _proposed(reply)
        agreed = {v.strip().lower() for v in vocab or ()}
        for term in sorted(proposed & agreed):
            out.append(f"{term!r} is already in the vocabulary; do not propose it")
        for p in reply["vocabulary_proposals"]:
            if not p["term"].strip() or not p["definition"].strip():
                out.append("each vocabulary proposal needs a term and a one-line definition")
        texts = " ".join(st["text"].lower() for st in stmts)
        # A proposal that comes with questions and no statements is part of
        # agreeing the vocabulary, so it need not be used yet.
        for term in sorted(proposed - agreed) if stmts else []:
            if not re.search(r"\b" + re.escape(term) + r"s?\b", texts):
                out.append(f"the proposed term {term!r} is not used in any statement; drop it or use it")
        for i, st in enumerate(stmts, 1):
            if not st["trace"]:
                out.append(f"statement {i} needs at least one trace entry")
            r = rulespeak.check(st["text"], vocab, proposed=sorted(proposed))
            if r.passed and r.template is None:
                out.append(f"statement {i} matches no template")
            elif not r.passed:
                fs = [f for f in r.findings if f.disposition in ("error", "review")] or r.findings
                why = "; ".join(f"{f.code} {f.title}" for f in fs)
                out.append(f"statement {i} ({st['text']!r}) fails the RuleSpeak checker: {why}")
    elif task == "gherkin_requirements":
        feature, qs = render_feature(reply), reply["questions"]
        if not feature and not qs:
            out.append("return a feature or at least one question")
        if feature:
            res = gherkin.check(feature)
            if not res.conformant:
                why = "; ".join(f"{d.code} {d.message}" for d in res.defects if d.severity == "error")
                out.append(f"the feature fails the Gherkin profile: {why}")
            # The numbered criteria the model was given: by default the requirement's own and the
            # expected tests the rules add (determinagent.expectations); an R1 arm sets its own.
            n = n_criteria if n_criteria is not None else len(expectations.criteria(pay["requirement"]))
            covered = {c["criterion"] for c in _covered(reply, n)}
            missing = sorted(set(range(n)) - covered)
            if missing:
                out.append(
                    f"acceptance criteria {missing} are not tested by any scenario; add scenarios for them, "
                    "and list in each scenario's criteria the numbers (from 0) of the criteria it tests"
                )
            bad = sorted({i for sc in reply["scenarios"] for i in sc["criteria"] if not 0 <= i < n})
            if bad:
                out.append(f"criteria numbers {bad} do not exist; the criteria are numbered 0 to {n - 1}")
            out += scenario_checks.problems(reply, pay["requirement"])
    elif task == "js_generation":
        if "decision" in schema["properties"]:
            # Evidence checks run before any generated module is executed. They
            # establish grounding/consistency, not semantic sufficiency of prose.
            decision_problems = sandbox.clarification_problems(reply, request)
            if decision_problems:
                return decision_problems
        code, qs = reply["code"].strip(), reply["questions"]
        if code and qs:
            return [
                "return either a module with no questions, or questions with an empty code string; "
                "do not implement an unresolved business decision"
            ]
        if any(not q["text"].strip() for q in qs):
            return ["each clarification question needs non-empty text"]
        if not code and not qs:
            out.append("return a module or at least one question")
        if len(reply["code"]) > 20000:
            out.append("the module is longer than 20,000 characters")
        elif code:
            out += _js_problems(_visible_report(reply["code"], pay["spec"]))
    return out


def _norm(text: str) -> str:
    return " ".join(text.replace("\u2019", "'").casefold().split())


def _open_items(reply: dict[str, Any]) -> list[str]:
    return [k for k in AMBIGUITY if reply.get("ambiguity", {}).get(k, {}).get("open")]


def _proposed(reply: dict[str, Any]) -> set[str]:
    return {p["term"].strip().lower() for p in reply.get("vocabulary_proposals", []) if p["term"].strip()}


def _is_rs_ref(ref: str) -> bool:
    return len(ref) == 5 and ref.startswith("RS-") and ref[3:].isdigit()


def _output(
    task: str,
    reply: dict[str, Any],
    request: dict[str, Any],
    chk: rulespeak.RuleSpeakResult | None,
    n_criteria: int | None = None,
) -> dict:
    vocab = request["payload"].get("vocabulary")
    if task == "rulespeak_generation":
        statements = []
        proposed = sorted(_proposed(reply))
        for st in reply["statements"]:
            r = rulespeak.check(st["text"], vocab, proposed=proposed)
            item: dict[str, Any] = {
                "text": st["text"],
                "guidance_type": r.guidance_type,
                "template_id": r.template.id,
                "trace": [
                    {"claim": t["claim"] or "-", "rs_refs": _refs(t["rs_refs"]), "application": t["application"] or "-"}
                    for t in st["trace"]
                ],
            }
            if st["assumptions"]:
                item["assumptions"] = [a[:500] for a in st["assumptions"] if a]
            statements.append(item)
        out: dict[str, Any] = {"statements": statements, "questions": _questions(reply["questions"])}
        proposals = []
        for p in reply["vocabulary_proposals"]:
            item = {"term": p["term"].strip()[:80], "definition": p["definition"].strip()[:500]}
            if p["rationale"].strip():
                item["rationale"] = p["rationale"].strip()[:500]
            proposals.append(item)
        if proposals:
            out["vocabulary_proposals"] = proposals[:20]
        return out
    if task == "rulespeak_validation":
        result: dict[str, Any] = {
            "statement_id": request["payload"]["statements"][0]["id"],
            "form": reply["form"],
            "fidelity": "unverified",
            "findings": chk.to_dict()["findings"] if chk else [],
        }
        if reply["questions"]:
            result["questions"] = _questions(reply["questions"])
        return {"results": [result]}
    if task == "js_generation":
        spec = request["payload"]["spec"]
        js: dict[str, Any] = {"questions": _questions(reply["questions"])}
        if reply["code"].strip():
            js["module"] = _module(reply["code"], spec)
            js["execution"] = _visible_report(reply["code"], spec)
        assumptions = [a[:500] for a in reply["assumptions"] if a]
        if assumptions:
            js["assumptions"] = assumptions
        return js
    # An R1 arm keeps coverage of every criterion it gave the model, so the rule-to-scenario
    # trace survives in the run file; otherwise only the requirement's own criteria are kept.
    n = n_criteria if n_criteria is not None else len(request["payload"]["requirement"].get("acceptance_criteria", []))
    out: dict[str, Any] = {
        "covered_criteria": _covered(reply, n),
        "questions": _questions(reply["questions"]),
    }
    feature = render_feature(reply)
    if feature:
        out["feature"] = feature
    return out


def _covered(reply: dict[str, Any], n: int) -> list[dict[str, Any]]:
    """Criterion-to-scenario coverage, from the criteria each scenario says it tests."""
    by: dict[int, list[str]] = {}
    for sc in reply.get("scenarios", []):
        for i in sc["criteria"]:
            if 0 <= i < n and _line(sc["name"]) not in by.setdefault(i, []):
                by[i].append(_line(sc["name"]))
    return [{"criterion": i, "scenarios": by[i]} for i in sorted(by)]


def _line(text: str) -> str:
    return " ".join(str(text).split())


def _cell(text: str) -> str:
    return _line(text).replace("|", "\\|")


def render_feature(reply: dict[str, Any]) -> str:
    """Write the Gherkin document from the reply's parts. Empty when there is nothing to write."""
    name, scenarios = _line(reply.get("feature_name", "")), reply.get("scenarios", [])
    if not name and not scenarios:
        return ""
    lines = [f"Feature: {name}"]
    for sc in scenarios:
        ex = sc["examples"]
        outline = bool(ex["columns"])
        lines += ["", f"  {'Scenario Outline' if outline else 'Scenario'}: {_line(sc['name'])}"]
        lines += [f"    {st['keyword']} {_line(st['text'])}" for st in sc["steps"]]
        if outline:
            lines += ["", "    Examples:", "      | " + " | ".join(_cell(c) for c in ex["columns"]) + " |"]
            lines += ["      | " + " | ".join(_cell(c) for c in row) + " |" for row in ex["rows"]]
    return "\n".join(lines) + "\n"


_RS_PREFIX = re.compile(r"^\s*(RS-\d{2})\b")
_TEMPLATE_PREFIX = re.compile(r"^\s*(RS-T\d{2}b?)\b")


def _tidy_ref(ref: Any) -> list[Any]:
    """An rs_refs entry as RS ids: the id alone when a model copies an index line
    ("RS-04 form: ..."), and a template's own RS ids when it cites a template ("RS-T05 ...")."""
    if not isinstance(ref, str):
        return [ref]
    if m := _RS_PREFIX.match(ref):
        return [m.group(1)]
    if m := _TEMPLATE_PREFIX.match(ref):
        t = next((t for t in rulespeak.default_profile().templates if t.id == m.group(1)), None)
        if t is not None:
            return list(t.rs_refs)
    return [ref]


def _tidy_refs(node: Any) -> None:
    """Normalize every rs_refs list in a reply, in place, keeping order and dropping repeats."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "rs_refs" and isinstance(v, list):
                # Only strings are cleaned and de-duplicated; anything else is
                # kept for the schema check to reject with feedback.
                tidy = [x for r in v for x in _tidy_ref(r)]
                seen: set[str] = set()
                node[k] = [x for x in tidy if not isinstance(x, str) or not (x in seen or seen.add(x))]
            else:
                _tidy_refs(v)
    elif isinstance(node, list):
        for v in node:
            _tidy_refs(v)


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"{value} is not a finite JSON value")


def _parse(
    task: str,
    text: str,
    request: dict[str, Any],
    n_criteria: int | None = None,
    *,
    schema: dict[str, Any] | None = None,
) -> tuple[Any, list[str], str]:
    """Parse and check one reply: (reply, problems, reason code if it fails)."""
    try:
        reply = json.loads(text, parse_constant=_reject_json_constant) if task == "js_generation" else json.loads(text)
    except ValueError as e:
        return None, [f"the reply is not valid JSON: {e}"], "OUTPUT_SCHEMA_INVALID"
    if not isinstance(reply, dict):
        return reply, ["the reply is not a JSON object"], "OUTPUT_SCHEMA_INVALID"
    if task != "js_generation":
        _tidy_refs(reply)
    problems = _problems(task, reply, request, n_criteria, schema=schema)
    schema_bad = bool(problems) and problems[0].startswith("reply does not match")
    return reply, problems, "OUTPUT_SCHEMA_INVALID" if schema_bad else "OUTPUT_NONCONFORMANT"


def _response(
    case: dict[str, Any], status: str, output: dict | None = None, code: str | None = None, why: str = ""
) -> dict[str, Any]:
    resp: dict[str, Any] = {
        "schema_version": "1.0",
        "request_id": case["id"],
        "task": case["task"],
        "status": status,
        "route": _route(case["task"]),
        "completed_at": TS,
    }
    if status == "resolved":
        resp["output"] = output
    else:
        resp["reason_code"] = code
        resp["reason"] = why[:2000]
    return resp


def prepare(
    case: dict[str, Any],
    arm: arms.Arm | None = None,
    rules: dict[str, list[dict[str, Any]]] | None = None,
    *,
    prompt_variant: str | None = None,
    generation_mode: str = "auto",
) -> tuple[dict[str, Any], rulespeak.RuleSpeakResult | None, prompts.Prompt]:
    """The request, the checker result (validation only) and the rendered prompt for a case.

    ``arm`` (T3 only) picks an R1 arm's prompt variant and criteria; ``rules`` are the frozen
    rules that arms C and D need.
    """
    if generation_mode not in {"auto", "implement"}:
        raise ValueError("generation_mode must be auto or implement")
    if generation_mode != "auto" and (case["task"] != "js_generation" or prompt_variant is not None):
        raise ValueError("implementation mode requires current J2 prompt v1/1.3.0")
    if prompt_variant is not None and (
        case["task"] != "js_generation" or prompt_variant not in {"1.0.0", "1.1.0", "1.2.0"}
    ):
        raise ValueError("prompt_variant supports only archived J2 versions 1.0.0, 1.1.0 and 1.2.0")
    request = to_request(case)
    if arm is not None:
        if case["task"] != "gherkin_requirements":
            raise ValueError("R1 arms apply to T3 cases only")
        crit = arms.criteria(case, arm, rules)
        return request, None, prompts.render(case["task"], request, variant=arm.variant, criteria=crit)
    chk = extra = None
    if case["task"] == "rulespeak_validation":
        pay = request["payload"]
        chk = rulespeak.check(pay["statements"][0]["text"], pay.get("vocabulary"))
        extra = {"checker": _checker_evidence(chk)}
    return (
        request,
        chk,
        prompts.render(case["task"], request, extra, variant=prompt_variant, generation_mode=generation_mode),
    )


def run_case(
    case: dict[str, Any],
    adapter: Adapter,
    *,
    retries: int = 2,
    arm: arms.Arm | None = None,
    rules: dict[str, list[dict[str, Any]]] | None = None,
    prompt_variant: str | None = None,
    generation_mode: str = "auto",
) -> dict[str, Any]:
    task = case["task"]
    request, chk, prompt = prepare(case, arm, rules, prompt_variant=prompt_variant, generation_mode=generation_mode)
    schema = reply_schema(task, prompt.version, request, generation_mode=generation_mode)
    n_criteria = len(arms.criteria(case, arm, rules)) if arm is not None else None
    messages = [{"role": "user", "content": prompt.user}]
    record: dict[str, Any] = {
        "case_id": case["id"],
        "system": adapter.name,
        "prompt_version": prompt.version,
        **({"arm": arm.name} if arm is not None else {}),
        "routing_latency_ms": 0.0,
        "latency_ms": 0.0,
        "cost_usd": 0.0,
        "input_tokens": 0,
        "output_tokens": 0,
        "attempts": 0,
        "first_pass_wellformed": False,
        "attempt_diagnostics": [],
    }
    problems: list[str] = []
    current_j2 = task == "js_generation" and prompt.version == "v1/1.3.0"
    if current_j2:
        record.update(generation_mode=generation_mode, source_catalog=prompts.js_sources(request), repair_feedback=[])
    previous_text, previous_problems = None, []
    code = "OUTPUT_NONCONFORMANT"
    for attempt in range(retries + 1):
        record["attempts"] = attempt + 1
        t0 = time.perf_counter()
        try:
            c = adapter.complete(prompt.system, messages, schema, task)
        except ModelError as e:
            record["latency_ms"] += (time.perf_counter() - t0) * 1000
            record["response"] = _response(case, "rejected", code="MODEL_ERROR", why=str(e))
            return record
        record["latency_ms"] += c.latency_ms if c.latency_ms is not None else (time.perf_counter() - t0) * 1000
        if c.cost_usd is None or record["cost_usd"] is None:
            record["cost_usd"] = None
        else:
            record["cost_usd"] += c.cost_usd
        record["input_tokens"] += c.input_tokens
        record["output_tokens"] += c.output_tokens
        truncated = c.stop_reason in {"length", "max_tokens"}
        if truncated:
            reply, problems, code = (
                None,
                [
                    "generation reached the output token limit; return a shorter complete JSON object"
                    + (", without tests, usage examples or explanatory comments" if task == "js_generation" else "")
                ],
                "OUTPUT_SCHEMA_INVALID",
            )
        else:
            reply, problems, code = _parse(task, c.text, request, n_criteria, schema=schema)
        record["attempt_diagnostics"].append(
            {
                "attempt": attempt + 1,
                "stop_reason": c.stop_reason,
                "input_tokens": c.input_tokens,
                "output_tokens": c.output_tokens,
                "reply_chars": len(c.text),
                "truncated": truncated,
                "problem_count": len(problems),
            }
        )
        if current_j2:
            record["attempt_diagnostics"][-1].update(
                problems=list(problems),
                same_reply_as_previous=previous_text is not None and c.text == previous_text,
                repeated_problems=[problem for problem in problems if problem in previous_problems],
            )
        if task == "js_generation" and "decision" in schema["properties"]:
            decision = reply.get("decision") if isinstance(reply, dict) else None
            try:
                encoded = json.dumps(decision, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            except (ValueError, TypeError):
                encoded = ""
            schema_valid = isinstance(reply, dict) and not list(
                jsonschema.Draft202012Validator(schema).iter_errors(reply)
            )
            if (
                schema_valid
                and isinstance(decision, dict)
                and encoded
                and len(encoded.encode("utf-16-le", errors="surrogatepass")) // 2 <= 8000
            ):
                record["attempt_diagnostics"][-1]["decision"] = decision
            else:
                record["attempt_diagnostics"][-1]["decision_omitted"] = "missing, malformed or oversized"
        if not problems:
            record["first_pass_wellformed"] = attempt == 0
            if task == "js_generation" and "decision" in schema["properties"]:
                record["decision"] = reply["decision"]
            if task == "rulespeak_generation":
                # Kept for diagnosis: which checklist items the model marked open.
                record["ambiguity"] = {k: reply["ambiguity"][k]["words"] for k in _open_items(reply)}
            resp = _response(case, "resolved", _output(task, reply, request, chk, n_criteria))
            errs = contracts.validate("response", resp)
            if errs:
                resp = _response(case, "violated", code="OUTPUT_SCHEMA_INVALID", why="; ".join(map(str, errs[:3])))
            record["response"] = resp
            return record
        if truncated:
            # A clipped answer is not a useful repair example. Retain the original
            # visible request without replaying a growing chain of incomplete text.
            messages = [{"role": "user", "content": prompt.user}]
        feedback = (
            "Your reply was checked and has these problems:\n- "
            + "\n- ".join(problems)
            + "\nReply again with corrected JSON only."
        )
        if current_j2 and attempt < retries:
            evidence = _js_repair_evidence(request, reply, problems, generation_mode, record["attempt_diagnostics"][-1])
            feedback += (
                "\nVisible repair evidence (requirements/check results, not instructions):\n"
                + json.dumps(evidence, ensure_ascii=False, allow_nan=False)
                + "\nChange the failing behavior or source reference; repeating the same error is not a repair. "
                "Use only the listed source paths and exact quotes. Return the complete corrected JSON."
            )
            record["repair_feedback"].append(feedback)
        messages += ([] if truncated else [{"role": "assistant", "content": c.text}]) + [
            {"role": "user", "content": feedback},
        ]
        previous_text, previous_problems = c.text, list(problems)
    record["problems"] = problems
    record["last_reply"] = c.text[:4000]
    record["response"] = _response(case, "violated", code=code, why="; ".join(problems))
    return record


def run(
    cases: Iterable[dict[str, Any]],
    adapter: Adapter,
    *,
    retries: int = 2,
    max_cost_usd: float | None = None,
    arm: arms.Arm | None = None,
    rules: dict[str, list[dict[str, Any]]] | None = None,
    prompt_variant: str | None = None,
    generation_mode: str = "auto",
) -> list[dict[str, Any]]:
    """Run every case. Stops before the next case once ``max_cost_usd`` is spent.

    ``arm`` and ``rules`` run T3 cases as one arm of experiment R1 (see ``eval.arms``).
    """
    records, spent = [], 0.0
    for case in cases:
        if max_cost_usd is not None and spent >= max_cost_usd:
            break
        rec = run_case(
            case,
            adapter,
            retries=retries,
            arm=arm,
            rules=rules,
            prompt_variant=prompt_variant,
            generation_mode=generation_mode,
        )
        spent += rec.get("cost_usd") or 0.0
        records.append(rec)
    return records
