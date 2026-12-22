"""Collect the 180 extracted intents (30 test cases x 6 configurations) for the second rating of the accuracy labels.

The 30 test cases are the sample in analysis/gt_reliability/sample.csv. For each test case, the six extracted
intents appear in random order and without the configuration name; key.csv maps each item to its configuration.

Run from the repository root (needs pandas, openpyxl):
  python analysis/label_reliability/build_label_sheet.py
Outputs (in analysis/label_reliability/): label_sheet.xlsx, key.csv
"""
import json
import random
import re
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "Data"
OUT = Path(__file__).resolve().parent
SEED = 20261222
CONFIGS = [("Qwen3.5-27B", "Independent"), ("Qwen3.5-27B", "Combined"), ("Qwen3.5-27B", "Chain"),
           ("DeepSeek-7B", "Independent"), ("Gemini-2.5-Flash", "Independent"), ("Gemini-3.1-Pro", "Independent")]
LABELS = ["Fully Aligned", "Partially Aligned", "Misaligned"]


def load_extractions(model, workflow):
    out = {}
    for path in (DATA / "LLM_Extraction" / model / workflow).glob("*/*.json"):
        for case in json.loads(path.read_text(encoding="utf-8"))["test_cases"]:
            out[(path.parent.name, case["test_case"])] = case
    assert len(out) == 210, (model, workflow, len(out))
    return out


def as_text(values):
    values = [v for v in (values or []) if str(v).strip()]
    if not values:
        return "(empty)"
    return values[0] if len(values) == 1 else "\n".join(f"{i}. {v}" for i, v in enumerate(values, 1))


def ground_truth(framework, case):
    text = (DATA / "Groundtruth" / framework / f"{case}.txt").read_text(encoding="utf-8")
    parts = re.split(r"\*\*Test (?:Objects?|Goals?|Activities)\*\*", text)
    assert len(parts) == 4, (framework, case)
    return [p.strip() for p in parts[1:]]


def main():
    sample = pd.read_csv(ROOT / "analysis" / "gt_reliability" / "sample.csv")
    extractions = {cfg: load_extractions(*cfg) for cfg in CONFIGS}
    rng = random.Random(SEED)
    rows, key = [], []
    for r in sample.itertuples():
        gt = ground_truth(r.framework, r.case)
        order = CONFIGS[:]
        rng.shuffle(order)
        for cfg in order:
            item = f"L{len(rows) + 1:03d}"
            e = extractions[cfg][(r.framework, r.case)]
            rows.append([item, r.no, f"{r.framework}/{r.case}", *gt,
                         as_text(e["objects"]), as_text(e["goals"]), as_text(e["activities"]), "", ""])
            key.append({"item": item, "framework": r.framework, "case": r.case, "configuration": " ".join(cfg)})
    assert len(rows) == 180
    pd.DataFrame(key).to_csv(OUT / "key.csv", index=False)

    wb = Workbook()
    ws = wb.active
    ws.title = "Labels"
    ws.append(["Item", "Test no", "Test case", "GT Objects", "GT Goals", "GT Activities",
               "Extracted Objects", "Extracted Goals", "Extracted Activities", "Label", "Notes"])
    for row in rows:
        ws.append(row)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for col, width in zip("ABCDEFGHIJK", (7, 8, 30, 30, 40, 55, 30, 40, 55, 18, 30)):
        ws.column_dimensions[col].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    choice = DataValidation(type="list", formula1='"' + ",".join(LABELS) + '"', allow_blank=True)
    ws.add_data_validation(choice)
    choice.add(f"J2:J{len(rows) + 1}")
    ws.freeze_panes = "D2"
    wb.save(OUT / "label_sheet.xlsx")
    print(pd.DataFrame(key).configuration.value_counts().to_string())


if __name__ == "__main__":
    main()
