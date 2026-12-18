"""Export an Inspect log into two CSVs for blind human grading.

- ``labels/to_label.csv``: one row per (sample, criterion) with an empty ``human`` column, in
  shuffled order and without the judge's verdict, so the human grade is not anchored on it.
- ``labels/judge.csv``: the judge's verdicts, kept apart until ``agreement`` joins them.
"""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

LABEL_FIELDS = ["sample_id", "category", "criterion_id", "criterion", "prompt", "response",
                "human"]
JUDGE_FIELDS = ["model", "sample_id", "criterion_id", "judge"]


def rows_from_samples(model: str, samples: list[dict], seed: int = 0) -> tuple[list, list]:
    """``samples``: dicts with id, prompt, response, category, criteria, verdicts."""
    to_label, judge = [], []
    for s in samples:
        for c in s["criteria"]:
            to_label.append({
                "sample_id": s["id"], "category": s["category"], "criterion_id": c["id"],
                "criterion": c["text"], "prompt": s["prompt"], "response": s["response"],
                "human": "",
            })
            judge.append({"model": model, "sample_id": s["id"], "criterion_id": c["id"],
                          "judge": s["verdicts"].get(c["id"], "MISSING")})
    random.Random(seed).shuffle(to_label)
    return to_label, judge


def samples_from_log(log_path: str) -> tuple[str, list[dict]]:
    from inspect_ai.log import read_eval_log

    log = read_eval_log(log_path)
    if log.status != "success":
        raise SystemExit(f"{log_path} did not finish (status: {log.status}); rerun make eval")
    out = []
    for s in log.samples or []:
        score = next(iter((s.scores or {}).values()), None)
        if score is None:
            continue
        out.append({
            "id": s.id,
            "prompt": s.input if isinstance(s.input, str) else str(s.input),
            "response": s.output.completion if s.output else "",
            "category": s.metadata.get("category", ""),
            "criteria": s.metadata.get("criteria", []),
            "verdicts": (score.metadata or {}).get("verdicts", {}),
        })
    return log.eval.model, out


def has_human_grades(path: Path) -> bool:
    if not path.exists():
        return False
    with path.open(newline="", encoding="utf-8-sig") as f:
        return any((r.get("human") or "").strip() for r in csv.DictReader(f))


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", help="Inspect log file (logs/*.eval)")
    p.add_argument("--out-dir", type=Path, default=Path("labels"))
    p.add_argument("--force", action="store_true", help="overwrite human grades")
    args = p.parse_args(argv)

    if has_human_grades(args.out_dir / "to_label.csv") and not args.force:
        p.error("to_label.csv already has human grades; move it away or pass --force")
    model, samples = samples_from_log(args.log)
    to_label, judge = rows_from_samples(model, samples)
    write_csv(args.out_dir / "to_label.csv", LABEL_FIELDS, to_label)
    write_csv(args.out_dir / "judge.csv", JUDGE_FIELDS, judge)
    print(f"{len(to_label)} rows to grade in {args.out_dir / 'to_label.csv'}")


if __name__ == "__main__":
    main()
