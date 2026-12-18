"""Runs the real Inspect task end to end with mock models: no API key, no cost."""

import pytest
from inspect_ai import eval as inspect_eval
from inspect_ai.model import ModelOutput, ModelUsage, get_model

from rubric_eval.export import rows_from_samples, samples_from_log
from rubric_eval.task import rubric_eval


def mock(text: str, n: int):
    out = ModelOutput.from_content("mockllm/model", text)
    out.usage = ModelUsage(input_tokens=1, output_tokens=1, total_tokens=2)
    return get_model("mockllm/model", custom_outputs=[out] * n, memoize=False)


def test_task_scores_and_exports(tmp_path):
    judge_reply = 'c1 ok.\n{"c1": "PASS", "c2": "FAIL", "c3": "PASS", "c4": "PASS"}'
    [log] = inspect_eval(
        rubric_eval(limit=2),
        model=mock("1. Better mood", 2),
        model_roles={"grader": mock(judge_reply, 2)},
        log_dir=str(tmp_path),
        display="none",
    )
    assert log.status == "success", log.error
    scores = {s.id: s.scores["rubric_judge"] for s in log.samples}
    # if-01: four equal-weight criteria, c2 FAIL -> 0.75. if-02: c2 is critical and FAIL -> 0
    assert round(scores["if-01"].value, 2) == 0.75
    assert scores["if-02"].value == 0.0
    assert scores["if-02"].metadata["verdicts"]["c2"] == "FAIL"

    model, samples = samples_from_log(log.location)
    to_label, judge = rows_from_samples(model, samples)
    assert len(to_label) == len(judge) == 7
    assert all(r["human"] == "" for r in to_label)
    assert "judge" not in to_label[0]
    assert {r["response"] for r in to_label} == {"1. Better mood"}


def test_model_is_never_its_own_judge(tmp_path):
    [log] = inspect_eval(rubric_eval(limit=1), model=mock('{"c1": "PASS"}', 2),
                         log_dir=str(tmp_path), display="none")
    assert log.status == "error"
    with pytest.raises(SystemExit):
        samples_from_log(log.location)
