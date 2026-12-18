"""Rubric logic: build the judge prompt, read its verdicts, turn them into a score.

Kept free of Inspect imports so it can be tested without a model.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Criterion:
    id: str
    text: str
    weight: float = 1.0
    critical: bool = False

    @classmethod
    def from_dict(cls, d: dict) -> Criterion:
        return cls(d["id"], d["text"], float(d.get("weight", 1.0)), bool(d.get("critical", False)))


JUDGE_TEMPLATE = """You are grading one AI response against a rubric.

Judge each criterion on its own. Do not reward length or confident tone. A criterion passes
only if the response clearly meets it; if it is unclear, it fails.

<task>
{prompt}
</task>

<response>
{response}
</response>

<rubric>
{rubric}
</rubric>

For each criterion write one short sentence of reasoning, then finish with a JSON object on
its own line that maps every criterion id to "PASS" or "FAIL", for example:
{example}
"""


def build_judge_prompt(prompt: str, response: str, criteria: list[Criterion]) -> str:
    rubric = "\n".join(f"- {c.id}: {c.text}" for c in criteria)
    example = json.dumps({c.id: "PASS" for c in criteria})
    return JUDGE_TEMPLATE.format(prompt=prompt, response=response, rubric=rubric, example=example)


_JSON_OBJECT = re.compile(r"\{[^{}]*\}", re.DOTALL)


def parse_verdicts(text: str, criterion_ids: list[str]) -> dict[str, bool | None]:
    """Read the judge's PASS/FAIL per criterion from the last JSON object in ``text``.

    A criterion the judge skipped, or marked with anything other than PASS/FAIL, is ``None``.
    """
    verdicts: dict[str, bool | None] = dict.fromkeys(criterion_ids)
    for match in reversed(_JSON_OBJECT.findall(text)):
        try:
            data = json.loads(match)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict):
            continue
        for cid in criterion_ids:
            value = str(data.get(cid, "")).strip().upper()
            verdicts[cid] = True if value == "PASS" else False if value == "FAIL" else None
        break
    return verdicts


def rubric_score(criteria: list[Criterion], verdicts: dict[str, bool | None]) -> float:
    """Weighted share of passed criteria. A failed or missing critical criterion scores 0."""
    if any(c.critical and verdicts.get(c.id) is not True for c in criteria):
        return 0.0
    total = sum(c.weight for c in criteria)
    if total == 0:
        return 0.0
    passed = sum(c.weight for c in criteria if verdicts.get(c.id) is True)
    return passed / total
