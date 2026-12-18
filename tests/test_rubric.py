from rubric_eval.rubric import Criterion, build_judge_prompt, parse_verdicts, rubric_score

CRIT = [
    Criterion("c1", "correct answer", 1, critical=True),
    Criterion("c2", "shows work", 1),
    Criterion("c3", "concise", 2),
]
IDS = ["c1", "c2", "c3"]


def test_prompt_lists_every_criterion():
    text = build_judge_prompt("Q?", "A.", CRIT)
    for c in CRIT:
        assert f"- {c.id}: {c.text}" in text
    assert '"c1": "PASS"' in text


def test_parse_uses_last_json_object():
    text = 'Example {"c1": "FAIL"} ... reasoning ...\n{"c1": "PASS", "c2": "fail", "c3": "PASS"}'
    assert parse_verdicts(text, IDS) == {"c1": True, "c2": False, "c3": True}


def test_parse_marks_missing_and_odd_values_as_none():
    assert parse_verdicts('{"c1": "PASS", "c2": "maybe"}', IDS) == {
        "c1": True, "c2": None, "c3": None}


def test_parse_without_json():
    assert parse_verdicts("no verdict here", IDS) == {"c1": None, "c2": None, "c3": None}


def test_parse_skips_broken_json():
    text = '{"c1": "PASS", "c2": "PASS", "c3": "PASS"}\n{c1: PASS broken}'
    assert parse_verdicts(text, IDS)["c3"] is True


def test_score_weighted():
    assert rubric_score(CRIT, {"c1": True, "c2": False, "c3": True}) == 3 / 4


def test_critical_fail_zeroes_score():
    assert rubric_score(CRIT, {"c1": False, "c2": True, "c3": True}) == 0.0
    assert rubric_score(CRIT, {"c1": None, "c2": True, "c3": True}) == 0.0


def test_from_dict_defaults():
    c = Criterion.from_dict({"id": "x", "text": "t"})
    assert c.weight == 1.0 and c.critical is False
