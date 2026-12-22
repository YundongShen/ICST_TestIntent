# Second rating of the accuracy labels (180 extracted intents)

The first author labeled most of the 1260 extracted intents of RQ1 (fully / partially / misaligned with the
ground truth). This folder holds the 180 extracted intents of the 30 test cases in
[../gt_reliability/sample.csv](../gt_reliability/sample.csv): 6 configurations × 30 test cases. A second author
labels them without knowing the configuration or the first author's label; we then measure the agreement.

## Files

| File | Contents |
|---|---|
| [label_sheet.xlsx](label_sheet.xlsx) | One row per extracted intent: ground truth, extracted Objects / Goals / Activities, an empty Label column |
| [key.csv](key.csv) | Configuration of each item (do not open before labeling) |
| [build_label_sheet.py](build_label_sheet.py) | Script that builds the two files above |

The test code is in [../gt_reliability/tests.md](../gt_reliability/tests.md) (the "Test no" column gives the section).
For each test case the six items appear in random order (seed 20261222). The original labels of these 180 items:
113 fully aligned, 46 partially aligned, 21 misaligned.

## Instructions for the second author

1. Finish the independent ground-truth check in [../gt_reliability](../gt_reliability) first: the label sheet
   shows the existing ground truth of the same 30 test cases.
2. Do not open `key.csv`, `Data/Comparison_Results`, `Data/LLM_Extraction`, or `Data/RQ2_Samples` before you finish.
3. For each row, read the test code and the ground truth, then choose a label for the extracted intent:
   - **Fully Aligned**: all elements convey the same verification meaning as the ground truth; minor
     differences in wording or detail are allowed.
   - **Partially Aligned**: at least one element has a material omission or deviation, but the overall meaning
     is preserved.
   - **Misaligned**: the meaning is not preserved. Empty and placeholder outputs are misaligned.
4. Write the reason for any partially aligned or misaligned label in the Notes column.

## After labeling

Compare the second author's labels with the original labels in `Data/Comparison_Results/manual_review.xlsx`
before any discussion: report the agreement rate and the weighted Cohen's κ (three ordered labels), overall and
per configuration, and the fully aligned rate of each configuration under both raters. Then discuss every
disagreement.
