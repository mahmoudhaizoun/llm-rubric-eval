import pytest

from rubric_eval.agreement import build_markdown, cohens_kappa, count_gaps, join, summarize


def test_kappa_perfect_and_chance():
    assert cohens_kappa([("PASS", "PASS"), ("FAIL", "FAIL")]) == pytest.approx(1.0)
    pairs = [("PASS", "PASS"), ("PASS", "FAIL"), ("FAIL", "PASS"), ("FAIL", "FAIL")]
    assert cohens_kappa(pairs) == pytest.approx(0.0)


def test_kappa_known_value():
    # 20 items: both PASS 10, both FAIL 5, human PASS/judge FAIL 3, human FAIL/judge PASS 2
    pairs = ([("PASS", "PASS")] * 10 + [("FAIL", "FAIL")] * 5
             + [("PASS", "FAIL")] * 3 + [("FAIL", "PASS")] * 2)
    # po = 0.75, pe = 0.65*0.6 + 0.35*0.4 = 0.53 -> kappa = 0.22/0.47
    assert cohens_kappa(pairs) == pytest.approx(0.22 / 0.47)


def test_kappa_undefined():
    assert cohens_kappa([]) is None
    assert cohens_kappa([("PASS", "PASS")] * 3) is None


def test_join_drops_unlabelled_and_normalises_case():
    human = [
        {"sample_id": "a", "criterion_id": "c1", "human": "pass", "category": "x"},
        {"sample_id": "a", "criterion_id": "c2", "human": "", "category": "x"},
        {"sample_id": "b", "criterion_id": "c1", "human": "FAIL", "category": "y"},
    ]
    judge = [
        {"sample_id": "a", "criterion_id": "c1", "judge": "PASS"},
        {"sample_id": "a", "criterion_id": "c2", "judge": "FAIL"},
        {"sample_id": "b", "criterion_id": "c1", "judge": "MISSING"},
    ]
    rows = join(human, judge)
    assert [(r["sample_id"], r["human"], r["judge"]) for r in rows] == [("a", "PASS", "PASS")]


def test_summary_counts_false_pass_and_fail():
    rows = [{"human": "FAIL", "judge": "PASS"}, {"human": "PASS", "judge": "FAIL"},
            {"human": "PASS", "judge": "PASS"}]
    s = summarize(rows)
    assert (s["n"], s["false_pass"], s["false_fail"]) == (3, 1, 1)


def test_markdown():
    rows = [
        {"sample_id": "a", "criterion_id": "c1", "criterion": "t", "category": "x",
         "human": "PASS", "judge": "PASS"},
        {"sample_id": "b", "criterion_id": "c1", "criterion": "t", "category": "y",
         "human": "FAIL", "judge": "PASS"},
    ]
    md = build_markdown(rows, {"judge_missing": 1, "ungraded": 0, "invalid": 0})
    assert "Compared pairs: 2. Left out: 1 with no verdict from the judge" in md
    assert "| all | 2 | 50% |" in md
    assert "## Disagreements (1)" in md
    assert "| b | c1: t | FAIL | PASS |" in md


def test_gaps_are_counted_by_reason():
    human = [{"human": "PASS"}, {"human": ""}, {"human": "pas"}]
    judge = [{"judge": "PASS"}, {"judge": "FAIL"}, {"judge": "MISSING"}]
    assert count_gaps(human, judge) == {"ungraded": 1, "invalid": 1, "judge_missing": 1}
