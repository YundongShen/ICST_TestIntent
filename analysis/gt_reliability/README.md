# Independent ground-truth check (30 test cases)

The first author wrote the ground truth for the 169 test cases outside the 41-test calibration subset.
This folder holds a random sample of 30 of those 169 test cases. A second author writes the Test Intent of
each sampled test independently; we then compare it with the existing ground truth, element by element,
with the same labels as in the calibration (Section V-A of the paper).

## Files

| File | Contents |
|---|---|
| [sample.csv](sample.csv) | The 30 sampled test cases (stratified by category, seed 20261222) |
| [tests.md](tests.md) | The code of the 30 test cases, as the first author saw it |
| [annotation_sheet.xlsx](annotation_sheet.xlsx) | Sheet for the second author: one row per test, Objects / Goals / Activities left empty |
| [calibration_tests.csv](calibration_tests.csv) | The 41 calibration test cases, excluded from the sample |
| [sample_tests.py](sample_tests.py) | Script that draws the sample and writes the files above |

Sample per category: Unit 11, Browser Automation 6, API 6, BDD 3, Integration 2, Performance 2.

## Instructions for the second author

1. Do not open `Data/Groundtruth`, `Data/LLM_Extraction`, `Data/Comparison_Results`, `Data/RQ2_Samples`, or `analysis/label_reliability`
   for the sampled test cases before you finish: they hold the existing ground truth or model extractions of the same tests.
2. Read each test in [tests.md](tests.md) and fill in Test Objects, Test Goals, and Test Activities in
   [annotation_sheet.xlsx](annotation_sheet.xlsx). Use only the test code shown.
3. Follow the extraction guidelines below, at the same level of detail as the two examples.
4. Write anything you are unsure about in the Notes column.

### Extraction guidelines (Section III of the paper)

- **Test Objects**: the entities invoked in the test whose behavior is inspected, or that set up an inspected
  behavior. Leave out drivers, tools, and constructs of the testing framework.
- **Test Goals**: what the test verifies about its focal Objects, and the criteria for success, as expressed
  in the test.
- **Test Activities**: the operations the test performs, in execution order, in plain language. Merge
  adjacent operations only when they serve one purpose (as in the examples).

### Examples (calibration tests, not in the sample)

`jest_spec/App.spec_2`

```
Test Objects:    Count Button in the App Component
Test Goals:      Verify that the button text changes correctly after clicking the count button.
Test Activities: 1. Render the App component.
                 2. Get the first button element, assert its existence and initial innerHTML as "count is 0".
                 3. Trigger the click event.
                 4. Again assert that the button's innerHTML changes to "count is 1".
```

`k6/soak`

```
Test Objects:    The API http://localhost:5249/urls/test
Test Goals:      Verify that this address can still return stable results under high concurrency.
Test Activities: 1. Increase the number of concurrent users to 5000 within 5 seconds, maintain this number
                    for 1 minute, and then have all users exit within the last 5 seconds.
                 2. Each virtual user immediately sends a GET request to this URL.
                 3. Ensure the returned HTTP status code is 301.
                 4. Pause for 1 second after each request before continuing.
```

## Comparison (after the sheet is filled in)

For each test and each element, label the second author's version against the existing ground truth:

- **Full Agreement**: same semantic meaning, even if the wording differs.
- **Partial Agreement**: minor differences in the semantics conveyed.
- **Disagreement**: little to no common semantic meaning.

Report the share of each label over the 90 comparisons (30 tests × 3 elements), next to the calibration
result (80% full, 14% partial, 6% disagreement). Discuss every partial agreement and disagreement; if the
existing ground truth is wrong, correct it, record the change, and recheck the accuracy labels of that test.
