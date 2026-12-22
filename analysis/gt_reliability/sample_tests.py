"""Draw the 30 test cases for the independent ground-truth check.

Population: the 169 test cases outside the 41-test calibration subset (Data/Peer_Review/peer_review.xlsx).
Stratified random sample by category with a fixed seed; API is sampled slightly above its share, and
every category gets at least 2 test cases.

Run from the repository root (needs pandas, openpyxl):
  python analysis/gt_reliability/sample_tests.py
Outputs (in analysis/gt_reliability/): calibration_tests.csv, sample.csv, tests.md, annotation_sheet.xlsx
"""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "Data"
OUT = Path(__file__).resolve().parent
SEED = 20261222
PER_CATEGORY = {"Unit": 11, "Browser Automation": 6, "API": 6, "BDD": 3, "Integration": 2, "Performance": 2}

# Test names as written in peer_review.xlsx -> (framework folder, test case id in Data/Test_Case).
CALIBRATION = [
    ("cucumber/demo.feature/add two numbers", "cucumber", "demo_1"),
    ("cucumber/demo.feature/subtract many cases", "cucumber", "demo_2"),
    ("cucumber/Login.feature/Logging in with correct credentials", "cucumber", "Login_1"),
    ("cucumber/Login.feature/Logging in with incorrect credentials", "cucumber", "Login_2"),
    ("cucumber/Login.feature/Visiting the profile page without being logged in", "cucumber", "Login_3"),
    ("cypress/kalkulator.cy.js/Dodawanie 2 + 3 = 5", "cypress", "kalkulator.cy_1"),
    ("cypress/kalkulator.cy.js/Mnożenie 6 × 7 = 42", "cypress", "kalkulator.cy_2"),
    ("cypress/kalkulator.cy.js/Czyszczenie ekranu", "cypress", "kalkulator.cy_3"),
    ("cypress/nav.cy.js", "cypress", "nav.cy"),
    ("jest_spec/App.spec.js/renders correctly", "jest_spec", "App.spec_1"),
    ("jest_spec/App.spec.js/count increments correctly", "jest_spec", "App.spec_2"),
    ("jest_test/jsx.test.js/installs interface", "jest_test", "jsx.test_1"),
    ("jest_test/jsx.test.js/creates a styling block", "jest_test", "jsx.test_2"),
    ("jest_test/SliderMenu.test.js/simple path", "jest_test", "SilderMenu.test_1"),
    ("jest_test/SliderMenu.test.js/error path", "jest_test", "SilderMenu.test_2"),
    ("jest_test/SliderMenu.test.js/Secondary path", "jest_test", "SilderMenu.test_3"),
    ("jest_test/SliderMenu.test.js/Parameter path", "jest_test", "SilderMenu.test_4"),
    ("jest_test/SliderMenu.test.js/three parameter path", "jest_test", "SilderMenu.test_5"),
    ("junit_spring/CountryResourceTest/shouldReturnCountries()", "junit_spring", "CountryResourceTest"),
    ("junit_unit/AssertTest.java/test1()", "junit_unit", "AssertTest"),
    ("junit_unit/UserServiceTest.java/testValidAge_inputPositiveNumber_shouldValidateSuccess()", "junit_unit", "UserServiceTest_1"),
    ("junit_unit/UserServiceTest.java/testCreateUser_validUserProvided_shouldCallRequestExecuteWithUser()", "junit_unit", "UserServiceTest_2"),
    ("k6/soak.js", "k6", "soak"),
    ("locust/locustfile_2.py", "locust", "locustfile_2"),
    ("playwright/api.spec.ts/renders the first page", "playwright", "api.spec_1"),
    ("playwright/api.spec.ts/gets heroic, legendary, and gog versions", "playwright", "api.spec_2"),
    ("playwright/top.spec.ts/navigation", "playwright", "top.spec_1"),
    ("playwright/top.spec.ts/navigate to login", "playwright", "top.spec_2"),
    ("playwright/top.spec.ts/search", "playwright", "top.spec_3"),
    ("pytest_api/test__3.py/TestGetWorkshop", "pytest_api", "test__3"),
    ("pytest_unit/ABS_test_.py/test_ABS_Scalar", "pytest_unit", "ABS_test__1"),
    ("pytest_unit/ABS_test_.py/test_ABS_Vector", "pytest_unit", "ABS_test__2"),
    ("pytest_unit/ABS_test_.py/test_ABS_OrderedPair", "pytest_unit", "ABS_test__3"),
    ("pytest_unit/ADD_test_.py/test_ADD_Vector_Vector", "pytest_unit", "ADD_test__1"),
    ("pytest_unit/ADD_test_.py/test_ADD_Vector_Scalar", "pytest_unit", "ADD_test__2"),
    ("pytest_unit/ADD_test_.py/test_ADD_OrderedPair_Vector", "pytest_unit", "ADD_test__3"),
    ("rtl/basic.test.tsx/adds and removes items correctly", "rtl", "basic.test"),
    ("supertest/app.test.js/should return response 200 and helloo, done", "supertest", "app.test_1"),
    ("supertest/app.test.js/should return wm, done", "supertest", "app.test_2"),
    ("supertest/app.test.js/should return wm, async", "supertest", "app.test_3"),
    ("supertest/posts.test.js/should return an empty array when no posts exist", "supertest", "posts.test"),
]


def main():
    cases = pd.read_csv(ROOT / "analysis" / "case_metrics.csv")[["framework", "case", "Category"]]
    calibration = pd.DataFrame(CALIBRATION, columns=["peer_review_name", "framework", "case"])
    assert len(calibration) == 41 and not calibration.duplicated(["framework", "case"]).any()
    assert len(calibration.merge(cases, on=["framework", "case"])) == 41
    calibration.to_csv(OUT / "calibration_tests.csv", index=False)

    keys = set(zip(calibration.framework, calibration.case))
    pool = cases[[k not in keys for k in zip(cases.framework, cases.case)]]
    assert len(pool) == 169
    sample = pd.concat([pool[pool.Category == cat].sample(n=n, random_state=SEED)
                        for cat, n in PER_CATEGORY.items()])
    sample = sample.sort_values(["Category", "framework", "case"]).reset_index(drop=True)
    sample.insert(0, "no", range(1, len(sample) + 1))
    sample["test_file"] = [next((DATA / "Test_Case" / f).glob(c + ".*")).relative_to(ROOT).as_posix()
                           for f, c in zip(sample.framework, sample.case)]
    sample.to_csv(OUT / "sample.csv", index=False)

    fence = {"cucumber": "gherkin", "junit_spring": "java", "junit_unit": "java", "pytest_api": "python",
             "pytest_unit": "python", "locust": "python", "rtl": "tsx", "playwright": "ts"}
    md = ["# Test cases for the independent ground-truth check", "",
          "Each section shows the test artifact exactly as the first author saw it when writing the ground truth",
          "(the test case with its imports and shared setup, from `Data/Test_Case`).", ""]
    for r in sample.itertuples():
        md += [f"## {r.no}. {r.framework}/{r.case} ({r.Category})", "", f"File: [{r.test_file}](../../{r.test_file})", "",
               "```" + fence.get(r.framework, "js"), (ROOT / r.test_file).read_text(encoding="utf-8").rstrip("\n"), "```", ""]
    (OUT / "tests.md").write_text("\n".join(md), encoding="utf-8")

    wb = Workbook()
    ws = wb.active
    ws.title = "Annotation"
    header = ["No", "Test case", "Category", "Test file", "Test Objects", "Test Goals", "Test Activities", "Notes"]
    ws.append(header)
    for r in sample.itertuples():
        ws.append([r.no, f"{r.framework}/{r.case}", r.Category, r.test_file, "", "", "", ""])
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for col, width in zip("ABCDEFGH", (5, 34, 18, 44, 40, 50, 70, 30)):
        ws.column_dimensions[col].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B2"
    wb.save(OUT / "annotation_sheet.xlsx")
    print(sample[["no", "framework", "case", "Category"]].to_string(index=False))


if __name__ == "__main__":
    main()
