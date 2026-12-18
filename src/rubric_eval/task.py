"""Inspect AI task: answer each prompt, then have a judge model grade it against its rubric.

    inspect eval src/rubric_eval/task.py --model anthropic/<model> \\
        --model-role grader=openai/<judge-model>
"""

from __future__ import annotations

import json
from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.model import get_model
from inspect_ai.scorer import Score, Target, mean, scorer, stderr
from inspect_ai.solver import TaskState, generate

from rubric_eval.rubric import Criterion, build_judge_prompt, parse_verdicts, rubric_score

DATA = Path(__file__).resolve().parents[2] / "data" / "prompts.jsonl"


def load_samples(path: Path = DATA) -> list[Sample]:
    samples = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        samples.append(
            Sample(
                id=row["id"],
                input=row["prompt"],
                target="",
                metadata={"category": row["category"], "criteria": row["criteria"]},
            )
        )
    return samples


@scorer(metrics=[mean(), stderr()])
def rubric_judge():
    async def score(state: TaskState, target: Target) -> Score:
        criteria = [Criterion.from_dict(c) for c in state.metadata["criteria"]]
        judge = get_model(role="grader", required=True)  # else Inspect lets the model grade itself
        prompt = build_judge_prompt(state.input_text, state.output.completion, criteria)
        result = await judge.generate(prompt)
        verdicts = parse_verdicts(result.completion, [c.id for c in criteria])
        return Score(
            value=rubric_score(criteria, verdicts),
            answer=state.output.completion,
            explanation=result.completion,
            metadata={
                "category": state.metadata["category"],
                "verdicts": {k: ("PASS" if v else "FAIL" if v is False else "MISSING")
                             for k, v in verdicts.items()},
            },
        )

    return score


@task
def rubric_eval(limit: int | None = None) -> Task:
    samples = load_samples()[:limit] if limit else load_samples()
    return Task(
        dataset=MemoryDataset(samples, name="rubric-prompts"),
        solver=generate(),
        scorer=rubric_judge(),
    )
