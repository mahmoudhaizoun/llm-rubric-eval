import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "prompts.jsonl"


def rows():
    return [json.loads(line) for line in DATA.read_text().splitlines() if line.strip()]


def test_ids_unique():
    ids = [r["id"] for r in rows()]
    assert len(ids) == len(set(ids))


def test_every_prompt_has_a_critical_criterion_and_unique_criterion_ids():
    for r in rows():
        cids = [c["id"] for c in r["criteria"]]
        assert len(cids) == len(set(cids)), r["id"]
        assert any(c["critical"] for c in r["criteria"]), r["id"]
        assert all(c["weight"] > 0 for c in r["criteria"]), r["id"]


def test_categories_balanced():
    from collections import Counter

    counts = Counter(r["category"] for r in rows())
    assert len(set(counts.values())) == 1, counts
