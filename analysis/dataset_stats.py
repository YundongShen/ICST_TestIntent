"""Dataset statistics: size and complexity of the 210 test cases per category, and their relation to the alignment labels.

Per test case:
  body_loc    non-blank, non-comment lines of the test case itself (line range from the repo's InputPipeline)
  input_loc   non-blank, non-comment lines of the text given to the model (Data/Test_Case file:
              test case + imports + shared setup)
  assertions  assertion statements in the test case itself (Gherkin: Then steps and the And/But steps after them)
  calls       function and method calls in the test case itself (Gherkin: number of steps)

Then relates these measures to the manual alignment labels in Data/Comparison_Results/manual_review.xlsx.
Requires pandas, openpyxl, scipy, tabulate. Run from the repository root:
  python analysis/dataset_stats.py
Outputs (in analysis/): case_ranges.json, case_metrics.csv, dataset_stats.md (the Page Object section of
dataset_stats.md was written by hand and is appended after the generated part).
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "Data"
OUT = ROOT / "analysis"
sys.path.insert(0, str(ROOT / "code"))

KEYWORDS = {
    "if", "for", "while", "switch", "catch", "function", "return", "typeof", "super", "elif", "with",
    "describe", "it", "test", "context", "beforeEach", "afterEach", "beforeAll", "afterAll", "before", "after",
    "and", "or", "not", "in", "lambda", "print", "new", "await", "async", "yield", "assert", "def", "class",
}
DECL = re.compile(r"(?:\bdef|\bfunction|\bvoid|\bclass|\bpublic|\bprivate|\bprotected|\bstatic)\s+$")
CALL = re.compile(r"\b([A-Za-z_]\w*)\s*\(")


def strip_comments(lines, fmt):
    out, in_block = [], False
    for line in lines:
        s = line.strip()
        if in_block:
            if "*/" in s:
                in_block = False
            continue
        if not s:
            continue
        if fmt in ("code/javascript", "code/java"):
            if s.startswith("//"):
                continue
            if s.startswith("/*"):
                if "*/" not in s:
                    in_block = True
                continue
            if s.startswith("*"):
                continue
        if fmt in ("code/python", "gherkin") and s.startswith("#"):
            continue
        out.append(line)
    return out


def count_assertions(lines, fmt, framework):
    text = "\n".join(lines)
    if fmt == "gherkin":
        n, in_then = 0, False
        for line in lines:
            word = line.strip().split(" ", 1)[0]
            if word in ("Given", "When"):
                in_then = False
            elif word == "Then":
                in_then = True
                n += 1
            elif word in ("And", "But", "*") and in_then:
                n += 1
        return n
    if fmt == "code/javascript":
        patterns = [r"\bexpect\s*\(", r"\bexpect\.\w+\s*\(", r"\bassert(?:\.\w+)?\s*\(", r"\.should\s*\((?!\s*(?:\(|function\b|\w+\s*=>))",
                    r"\bcheck\s*\(", r"\bfail\s*\("]
        if framework == "cypress":
            patterns.append(r"\.and\s*\(")
    elif fmt == "code/python":
        patterns = [r"(?m)^\s*assert\b", r"\bself\.assert\w*\s*\(", r"\bpytest\.raises\b", r"\.failure\s*\(",
                    r"\bassert_\w+\s*\("]
    else:  # java
        patterns = [r"\bassert\w*\s*\(", r"\bverify\s*\(", r"\bfail\s*\("]
    return sum(len(re.findall(p, text)) for p in patterns)


def count_calls(lines, fmt):
    if fmt == "gherkin":
        return sum(line.strip().split(" ", 1)[0] in ("Given", "When", "Then", "And", "But", "*") for line in lines)
    n = 0
    for line in lines:
        for m in CALL.finditer(line):
            if m.group(1) in KEYWORDS or DECL.search(line[: m.start()]):
                continue
            n += 1
    return n


def case_ranges():
    """Split every suite with the framework's own Input Layer and record each test case's line range."""
    from layers.input import InputPipeline
    rows = []
    for path in sorted((DATA / "Test_Suite").glob("*/*")):
        for case in InputPipeline().run(str(path)):
            rows.append(dict(framework=path.parent.name, suite=path.name, case_id=case.case_id,
                             start=case.start_line, end=case.end_line, fmt=case.format))
    assert len(rows) == 210
    (OUT / "case_ranges.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    return rows


def measure():
    rows = case_ranges()
    records = []
    for r in rows:
        suite_lines = (DATA / "Test_Suite" / r["framework"] / r["suite"]).read_text(encoding="utf-8").splitlines()
        body = strip_comments(suite_lines[r["start"] - 1: r["end"]], r["fmt"])
        case_file = next((DATA / "Test_Case" / r["framework"]).glob(r["case_id"] + ".*"))
        given = strip_comments(case_file.read_text(encoding="utf-8").splitlines(), r["fmt"])
        records.append(dict(framework=r["framework"], case=r["case_id"], body_loc=len(body),
                            input_loc=len(given), assertions=count_assertions(body, r["fmt"], r["framework"]),
                            calls=count_calls(body, r["fmt"])))
    return pd.DataFrame(records)


def main():
    m = measure()
    lab = pd.read_excel(DATA / "Comparison_Results" / "manual_review.xlsx", sheet_name="Labels")
    lab = lab.rename(columns={"Test Case": "case", "Framework": "framework"})
    df = lab.merge(m, on=["framework", "case"], how="inner", validate="one_to_one")
    assert len(df) == 210
    df.to_csv(OUT / "case_metrics.csv", index=False)

    order = ["Unit", "Integration", "API", "Browser Automation", "Performance", "BDD"]
    lines = ["# Test size and complexity per category", ""]

    def mi(s):  # median [IQR]
        return f"{s.median():g} [{s.quantile(.25):g}-{s.quantile(.75):g}]"

    table = []
    for cat in order + ["Overall"]:
        g = df if cat == "Overall" else df[df.Category == cat]
        table.append({"Category": cat, "n": len(g), "Body LOC": mi(g.body_loc), "Body LOC max": g.body_loc.max(),
                      "Input LOC": mi(g.input_loc), "Assertions": mi(g.assertions),
                      "No assertion": f"{(g.assertions == 0).sum()}", "Calls": mi(g.calls)})
    lines.append(pd.DataFrame(table).to_markdown(index=False))
    lines += ["", "Median [interquartile range]. Body = the test case itself; Input = text given to the model.", ""]

    score = {"Fully Aligned": 2, "Partially Aligned": 1, "Misaligned": 0}
    configs = [c for c in lab.columns if "Independent" in c or "Combined" in c or "Chain" in c]
    lines += ["# Alignment vs. complexity", "",
              "Spearman rho between each measure and the label (2 = fully, 1 = partially, 0 = misaligned).", ""]
    corr = []
    for c in configs:
        y = df[c].map(score)
        row = {"Configuration": c}
        for v in ("body_loc", "input_loc", "assertions", "calls"):
            rho, p = stats.spearmanr(df[v], y)
            row[v] = f"{rho:+.2f} (p={p:.2f})"
        corr.append(row)
    lines.append(pd.DataFrame(corr).to_markdown(index=False))

    df["size_band"] = pd.qcut(df.body_loc, 3, labels=["short", "medium", "long"])
    bands = df.groupby("size_band", observed=True).body_loc.agg(["min", "max", "count"])
    lines += ["", "Fully aligned rate by body-LOC tertile:", "",
              "Tertile bounds: " + "; ".join(f"{b}: {r['min']}-{r['max']} lines (n={r['count']})"
                                             for b, r in bands.iterrows()), ""]
    rate = []
    for c in configs:
        row = {"Configuration": c}
        for b, g in df.groupby("size_band", observed=True):
            row[b] = f"{(g[c] == 'Fully Aligned').mean():.1%}"
        rate.append(row)
    lines.append(pd.DataFrame(rate).to_markdown(index=False))

    main_cfg = "Qwen3.5-27B Independent"
    full = df[main_cfg] == "Fully Aligned"
    u = stats.mannwhitneyu(df.body_loc[full], df.body_loc[~full])
    lines += ["", f"{main_cfg}: body LOC of fully aligned tests median {df.body_loc[full].median():g} "
                  f"vs. not fully aligned {df.body_loc[~full].median():g} (Mann-Whitney p={u.pvalue:.2f}).", ""]
    unit = df[df.Category == "Unit"]
    rho, p = stats.spearmanr(unit.body_loc, unit[main_cfg].map(score))
    lines.append(f"Within Unit tests only (n={len(unit)}), {main_cfg}: Spearman rho body LOC = {rho:+.2f} (p={p:.2f}).")
    page_objects = OUT / "page_objects.md"
    extra = "\n" + page_objects.read_text(encoding="utf-8") if page_objects.exists() else ""
    (OUT / "dataset_stats.md").write_text("\n".join(lines) + "\n" + extra, encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
