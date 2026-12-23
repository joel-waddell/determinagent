"""Versioned prompt templates for the model-backed tasks (Phase 0.4).

Each ``prompts/<version>/<task>.md`` file has a small front matter block, a
``# system`` section and a ``# user`` section. Placeholders use ``$name``
(``string.Template``), so JSON braces in a prompt need no escaping. Profile
facts (templates, keywords, lexicon) are rendered from the spec files, so a
prompt cannot drift from the checker that validates its output.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from importlib import resources
from string import Template
from typing import Any

import yaml

from ..conformance import gherkin, rulespeak

VERSION = "v1"
TASKS = ("rulespeak_generation", "rulespeak_validation", "gherkin_requirements", "js_generation")


@dataclass(frozen=True)
class PromptTemplate:
    task: str
    version: str
    system: Template
    user: Template


@dataclass(frozen=True)
class Prompt:
    task: str
    version: str
    system: str
    user: str


def _text(version: str, name: str) -> str:
    return resources.files(__package__).joinpath(version, name).read_text(encoding="utf-8")


@cache
def load(task: str, version: str = VERSION, variant: str | None = None) -> PromptTemplate:
    """Load a prompt. ``variant`` picks ``<task>@<variant>.md``, a pinned older or experimental
    version kept beside the current one (for example the R1 arms, docs/rules-first-pipeline.md)."""
    raw = _text(version, f"{task}@{variant}.md" if variant else f"{task}.md")
    if not raw.startswith("---\n"):
        raise ValueError(f"{task}.md has no front matter")
    _, front, body = raw.split("---\n", 2)
    meta = yaml.safe_load(front)
    if meta.get("task") != task:
        raise ValueError(f"{task}.md declares task {meta.get('task')!r}")
    head, sep, user = body.partition("\n# user\n")
    if not sep or "# system\n" not in head:
        raise ValueError(f"{task}.md needs '# system' and '# user' sections")
    system = head.split("# system\n", 1)[1]
    return PromptTemplate(task, f"{version}/{meta['version']}", Template(system.strip()), Template(user.strip()))


def _profile_facts() -> dict[str, str]:
    p = rulespeak.default_profile()
    raw = yaml.safe_load(resources.files("determinagent.spec").joinpath("rulespeak.yaml").read_text(encoding="utf-8"))
    templates = "\n".join(f'- {t.id} ({t.guidance}): {t.form} Example: "{t.example}"' for t in p.templates)
    return {
        "templates": templates,
        "determiners": ", ".join(raw["determiners"]),
        "max_words": str(p.max_words),
        "system_terms": ", ".join(f'"{w}"' for w in p.lexicon.get("system_terms", [])[:8]),
        "vague_terms": ", ".join(f'"{w}"' for w in p.lexicon.get("vague_terms", [])[:8]),
        "rs_index": _text(VERSION, "rs_index.md").strip(),
        "max_steps": str(gherkin.default_profile().max_steps),
    }


def _js_facts(spec: dict[str, Any]) -> dict[str, str]:
    raw = yaml.safe_load(resources.files("determinagent.spec").joinpath("javascript.yaml").read_text(encoding="utf-8"))
    name = spec["name"]
    export = (
        f"export default function {name}(...) {{ ... }}"
        if spec.get("export") == "default"
        else f"export function {name}(...) {{ ... }} (a named export called {name})"
    )
    return {
        "ecma_version": str(raw["language"]["ecma_version"]),
        "max_lines": str(raw["language"]["max_lines"]),
        "blocked_globals": ", ".join(raw["globals"]["blocked"]),
        "export_rule": export,
    }


def js_sources(request: dict[str, Any]) -> list[dict[str, str]]:
    """Catalog existing visible text fields, not claims about their sufficiency.

    Paths mirror the J2 checker's allowed fields. Missing, blank and non-text
    values cannot become citation choices. Caller text remains data.
    """
    sources = []

    def add(path, value):
        if isinstance(value, str) and value.strip():
            sources.append({"path": path, "text": value})

    spec = request["payload"]["spec"]
    add("/payload/spec/behavior", spec.get("behavior"))
    for index, param in enumerate(spec.get("params", [])):
        for field in ("type", "description"):
            add(f"/payload/spec/params/{index}/{field}", param.get(field))
    for field in ("type", "description"):
        add(f"/payload/spec/returns/{field}", spec.get("returns", {}).get(field))
    for index, constraint in enumerate(spec.get("constraints", [])):
        add(f"/payload/spec/constraints/{index}", constraint)
    for index, clarification in enumerate(request.get("clarifications", [])):
        for field in ("answer", "chosen_alternative"):
            add(f"/clarifications/{index}/{field}", clarification.get(field))
    return sources


def render(
    task: str,
    request: dict[str, Any],
    extra: dict[str, str] | None = None,
    version: str = VERSION,
    *,
    variant: str | None = None,
    criteria: list[str] | None = None,
    generation_mode: str = "auto",
) -> Prompt:
    """Render the prompt for a v1 request. ``extra`` supplies runtime values such as checker output.

    For T3, ``criteria`` replaces the default numbered criteria (the requirement's own plus the
    expected tests), so an experiment arm can give the model a different list.
    """
    t = load(task, version, variant)
    if generation_mode not in {"auto", "implement"}:
        raise ValueError("generation_mode must be auto or implement")
    if generation_mode != "auto" and (task != "js_generation" or t.version != "v1/1.3.0"):
        raise ValueError("implementation mode requires current J2 prompt v1/1.3.0")
    pay = request["payload"]
    values = _profile_facts()
    vocab = pay.get("vocabulary") or []
    values["vocabulary"] = ", ".join(v if isinstance(v, str) else v.get("term", str(v)) for v in vocab) or "(none)"
    if task == "rulespeak_generation":
        values["intent"] = pay["intent"].get("free_text") or json.dumps(pay["intent"])
    elif task == "rulespeak_validation":
        values["statement"] = pay["statements"][0]["text"]
    elif task == "gherkin_requirements":
        values["requirement"] = json.dumps(pay["requirement"], indent=2, ensure_ascii=False)
        from .. import expectations  # noqa: PLC0415 (expectations imports eval, which imports prompts)

        crit = criteria if criteria is not None else expectations.criteria(pay["requirement"])
        values["criteria"] = "\n".join(f"{i}: {c}" for i, c in enumerate(crit)) or "(none given)"
    elif task == "js_generation":
        values.update(_js_facts(pay["spec"]))
        values["spec"] = json.dumps(pay["spec"], indent=2, ensure_ascii=False)
        values["clarifications"] = json.dumps(request.get("clarifications", []), indent=2, ensure_ascii=False)
        values["sources"] = json.dumps(js_sources(request), indent=2, ensure_ascii=False)
        values["generation_policy"] = (
            "The caller explicitly selected implementation mode. Attempt the specified module; do not return "
            "questions or open decisions. This policy is not proof that the requirements are complete. "
            "Do not invent requirements or conceal conflicts in assumptions. A reply that cannot meet the "
            "implementation contract remains unresolved for review; never claim checks passed."
            if generation_mode == "implement"
            else "The caller selected automatic decision mode. Implement when visible requirements settle the "
            "behavior; otherwise ask only about a genuinely unresolved observable choice."
        )
    values.update(extra or {})
    return Prompt(task, t.version, t.system.substitute(values), t.user.substitute(values))
