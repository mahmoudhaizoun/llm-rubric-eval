"""Turn labels/to_label.csv into labels/grade.html, a page for grading with PASS/FAIL buttons.

The page works offline, shows nothing about the judge, keeps progress in the browser and
downloads a finished to_label.csv.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rubric_eval.agreement import read_csv
from rubric_eval.export import LABEL_FIELDS

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Grade the answers</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root { color-scheme: light dark; }
body { font: 16px/1.5 system-ui, sans-serif; max-width: 760px; margin: 0 auto;
       padding: 0 16px 80px; }
header { position: sticky; top: 0; background: Canvas; padding: 12px 0;
         border-bottom: 1px solid #8886; }
section { padding: 24px 0; border-bottom: 1px solid #8886; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; font: inherit; margin: 4px 0 16px;
      padding: 12px; border: 1px solid #8886; border-radius: 6px; }
fieldset { border: 0; padding: 0; margin: 0 0 14px; }
legend { padding: 0; }
label { display: inline-block; margin: 4px 20px 0 0; padding: 4px 0; cursor: pointer; }
button { font: inherit; padding: 6px 14px; }
</style></head><body>
<header><span id="count" role="status"></span> <button id="save">Download grades</button></header>
<p>For each check, choose PASS only if the answer clearly meets it. If you are unsure, choose FAIL.
Grade from your own reading, and look facts up if you need to. Progress is saved in this
browser.</p>
<main></main>
<script type="application/json" id="data">__DATA__</script>
<script>
const { fields, rows, key } = JSON.parse(document.getElementById("data").textContent);
let saved = {};
try { saved = JSON.parse(localStorage.getItem(key)) || {}; } catch {}
const rowKey = r => r.sample_id + "/" + r.criterion_id;
for (const r of rows) r.human = saved[rowKey(r)] || r.human;
const add = (parent, tag, text) => {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  return parent.appendChild(el);
};
const count = () => {
  const done = rows.filter(r => r.human).length;
  document.getElementById("count").textContent = `${done} of ${rows.length} checks graded`;
};
const groups = new Map();
for (const r of rows) groups.set(r.sample_id, [...(groups.get(r.sample_id) || []), r]);
let n = 0;
for (const [id, checks] of groups) {
  const s = add(document.querySelector("main"), "section");
  add(s, "h2", `Answer ${++n} of ${groups.size}`);
  add(s, "strong", "Question"); add(s, "pre", checks[0].prompt);
  add(s, "strong", "AI's answer"); add(s, "pre", checks[0].response);
  checks.sort((a, b) => a.criterion_id.localeCompare(b.criterion_id));
  for (const r of checks) {
    const f = add(s, "fieldset");
    add(f, "legend", r.criterion);
    for (const v of ["PASS", "FAIL"]) {
      const l = add(f, "label"), i = add(l, "input");
      i.type = "radio"; i.name = rowKey(r); i.checked = r.human === v;
      i.onchange = () => {
        r.human = saved[rowKey(r)] = v;
        try { localStorage.setItem(key, JSON.stringify(saved)); } catch {}
        count();
      };
      l.append(" " + v);
    }
  }
}
count();
document.getElementById("save").onclick = () => {
  const q = v => '"' + String(v).replaceAll('"', '""') + '"';
  const csv = [fields, ...rows.map(r => fields.map(f => r[f]))].map(l => l.map(q).join(","));
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["\\ufeff" + csv.join("\\r\\n") + "\\r\\n"]));
  a.download = "to_label.csv"; a.click();
};
</script></body></html>
"""


def build_page(rows: list[dict], key: str) -> str:
    data = json.dumps({"fields": LABEL_FIELDS, "rows": rows, "key": key})
    # "<" is escaped so an answer containing "</script>" cannot end the data block.
    return PAGE.replace("__DATA__", data.replace("<", "\\u003c"))


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--labels", type=Path, default=Path("labels/to_label.csv"))
    p.add_argument("--out", type=Path, default=Path("labels/grade.html"))
    args = p.parse_args(argv)
    key = f"grades-{args.labels.stat().st_mtime_ns}"
    args.out.write_text(build_page(read_csv(args.labels), key), encoding="utf-8")
    print(f"Open {args.out} in a browser")


if __name__ == "__main__":
    main()
