"""Compare the judge's verdicts with human grades and write results/AGREEMENT.md.

Reports raw agreement, Cohen's kappa (agreement corrected for chance), how often the judge
passes something the human failed (false pass) and the reverse, split by category, plus every
disagreement so it can be read case by case.
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

VALID = {"PASS", "FAIL"}


def cohens_kappa(pairs: list[tuple[str, str]]) -> float | None:
    """Kappa for two raters over PASS/FAIL labels. None if undefined (no pairs or no spread)."""
    n = len(pairs)
    if n == 0:
        return None
    observed = sum(a == b for a, b in pairs) / n
    p_a = sum(a == "PASS" for a, _ in pairs) / n
    p_b = sum(b == "PASS" for _, b in pairs) / n
    expected = p_a * p_b + (1 - p_a) * (1 - p_b)
    if expected == 1:
        return None
    return (observed - expected) / (1 - expected)


def join(human_rows: list[dict], judge_rows: list[dict]) -> list[dict]:
    judge = {(r["sample_id"], r["criterion_id"]): r["judge"].strip().upper() for r in judge_rows}
    joined = []
    for r in human_rows:
        h = r.get("human", "").strip().upper()
        j = judge.get((r["sample_id"], r["criterion_id"]), "")
        if h in VALID and j in VALID:
            joined.append({**r, "human": h, "judge": j})
    return joined


def count_gaps(human_rows: list[dict], judge_rows: list[dict]) -> dict[str, int]:
    """Pairs left out of the comparison, by reason."""
    human = [r.get("human", "").strip().upper() for r in human_rows]
    return {
        "ungraded": sum(not h for h in human),
        "invalid": sum(bool(h) and h not in VALID for h in human),
        "judge_missing": sum(r["judge"].strip().upper() not in VALID for r in judge_rows),
    }


def summarize(rows: list[dict]) -> dict:
    pairs = [(r["human"], r["judge"]) for r in rows]
    n = len(pairs)
    return {
        "n": n,
        "agreement": sum(h == j for h, j in pairs) / n if n else None,
        "kappa": cohens_kappa(pairs),
        "false_pass": sum(h == "FAIL" and j == "PASS" for h, j in pairs),
        "false_fail": sum(h == "PASS" and j == "FAIL" for h, j in pairs),
    }


def _fmt(x: float | None, pct: bool = False) -> str:
    if x is None:
        return "n/a"
    return f"{100 * x:.0f}%" if pct else f"{x:.2f}"


def build_markdown(rows: list[dict], gaps: dict[str, int]) -> str:
    overall = summarize(rows)
    lines = [
        "# Judge vs human agreement", "",
        f"Compared pairs: {overall['n']}. Left out: {gaps['judge_missing']} with no verdict from "
        f"the judge, {gaps['ungraded']} without a human grade, {gaps['invalid']} with a human "
        "grade other than PASS or FAIL.",
        "",
        "| scope | pairs | agreement | kappa | judge false pass | judge false fail |",
        "|---|---|---|---|---|---|",
    ]

    def row(name: str, s: dict) -> str:
        return (f"| {name} | {s['n']} | {_fmt(s['agreement'], pct=True)} | {_fmt(s['kappa'])} "
                f"| {s['false_pass']} | {s['false_fail']} |")

    lines.append(row("all", overall))
    by_cat: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_cat[r.get("category") or "unknown"].append(r)
    lines += [row(cat, summarize(by_cat[cat])) for cat in sorted(by_cat)]

    disagreements = [r for r in rows if r["human"] != r["judge"]]
    lines += ["", f"## Disagreements ({len(disagreements)})", ""]
    if disagreements:
        lines += ["| sample | criterion | human | judge |", "|---|---|---|---|"]
        lines += [f"| {r['sample_id']} | {r['criterion_id']}: {r.get('criterion', '')} "
                  f"| {r['human']} | {r['judge']} |" for r in disagreements]
    return "\n".join(lines) + "\n"


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--human", type=Path, default=Path("labels/to_label.csv"))
    p.add_argument("--judge", type=Path, default=Path("labels/judge.csv"))
    p.add_argument("--out", type=Path, default=Path("results/AGREEMENT.md"))
    args = p.parse_args(argv)

    human = read_csv(args.human)
    judge = read_csv(args.judge)
    rows = join(human, judge)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build_markdown(rows, gaps=count_gaps(human, judge)))
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
