# Test size and complexity per category

| Category           |   n | Body LOC         |   Body LOC max | Input LOC     | Assertions   |   No assertion | Calls      |
|:-------------------|----:|:-----------------|---------------:|:--------------|:-------------|---------------:|:-----------|
| Unit               |  91 | 5 [4-8]          |             23 | 11 [8-18.5]   | 1 [1-2]      |              0 | 3 [3-6.5]  |
| Integration        |  11 | 6 [4.5-10]       |             20 | 31 [26.5-37]  | 1 [1-2]      |              1 | 5 [3-10]   |
| API                |  32 | 8.5 [6-12]       |             30 | 17 [10-39.25] | 2 [1-3]      |              0 | 6 [4-9]    |
| Browser Automation |  45 | 7 [6-11]         |             24 | 12 [10-16]    | 1 [1-3]      |              5 | 8 [5-13]   |
| Performance        |  12 | 22 [20.75-29.25] |             38 | 25 [21-29.25] | 1 [0-1.25]   |              5 | 6.5 [5-11] |
| BDD                |  19 | 7 [6-10]         |             13 | 11 [7-14]     | 1 [1-2]      |              0 | 3 [3-5]    |
| Overall            | 210 | 7 [5-10]         |             38 | 13 [9-20.75]  | 1 [1-2]      |             11 | 5 [3-8]    |

Median [interquartile range]. Body = the test case itself; Input = text given to the model.

# Alignment vs. complexity

Spearman rho between each measure and the label (2 = fully, 1 = partially, 0 = misaligned).

| Configuration                | body_loc       | input_loc      | assertions     | calls          |
|:-----------------------------|:---------------|:---------------|:---------------|:---------------|
| Qwen3.5-27B Independent      | +0.31 (p=0.00) | +0.30 (p=0.00) | +0.09 (p=0.18) | +0.12 (p=0.08) |
| Qwen3.5-27B Combined         | +0.20 (p=0.00) | +0.41 (p=0.00) | +0.05 (p=0.50) | +0.14 (p=0.05) |
| Qwen3.5-27B Chain            | +0.08 (p=0.25) | +0.02 (p=0.74) | -0.07 (p=0.31) | +0.02 (p=0.76) |
| DeepSeek-7B Independent      | +0.02 (p=0.79) | -0.02 (p=0.80) | -0.05 (p=0.43) | +0.02 (p=0.74) |
| Gemini-2.5-Flash Independent | +0.24 (p=0.00) | +0.27 (p=0.00) | +0.16 (p=0.02) | +0.15 (p=0.03) |
| Gemini-3.1-Pro Independent   | +0.18 (p=0.01) | +0.19 (p=0.01) | -0.03 (p=0.71) | +0.05 (p=0.51) |

Fully aligned rate by body-LOC tertile:

Tertile bounds: short: 3-5 lines (n=71); medium: 6-9 lines (n=76); long: 10-38 lines (n=63)

| Configuration                | short   | medium   | long   |
|:-----------------------------|:--------|:---------|:-------|
| Qwen3.5-27B Independent      | 70.4%   | 90.8%    | 93.7%  |
| Qwen3.5-27B Combined         | 49.3%   | 47.4%    | 63.5%  |
| Qwen3.5-27B Chain            | 57.7%   | 61.8%    | 68.3%  |
| DeepSeek-7B Independent      | 22.5%   | 38.2%    | 14.3%  |
| Gemini-2.5-Flash Independent | 71.8%   | 81.6%    | 90.5%  |
| Gemini-3.1-Pro Independent   | 85.9%   | 89.5%    | 96.8%  |

Qwen3.5-27B Independent: body LOC of fully aligned tests median 7 vs. not fully aligned 5 (Mann-Whitney p=0.00).

Within Unit tests only (n=91), Qwen3.5-27B Independent: Spearman rho body LOC = +0.40 (p=0.00).

# Page Objects and code in other files (browser and BDD tests)

What the model received: the test case, the imports, and the shared setup from the same file
(code/layers/input/normalizer.py). Code in other files is not given, except Gherkin step definitions,
which the input layer links when it finds them.

- None of the 45 browser tests (16 suites) uses a Page Object class.
- 7 browser tests call helper code defined in other files that the model did not receive:
  - cypress/Frames.cy_2: custom command cy.getIframe (defined in the Cypress support files)
  - playwright/api.spec_1, api.spec_2: electronTest from ./helpers
  - playwright/qa.spec_1 to qa.spec_4: test and waitForApp from ./fixtures/base.fixture, mockApiRoutes from ./fixtures/api-mocks.fixture
- Labels for these 7 tests (Qwen3.5-27B Independent): 6 fully aligned, 1 partially aligned (Frames.cy_2).
  The other 38 browser tests: 81.6% fully aligned.
  The ground truth was written from the same single file, so neither the ground truth nor the extraction uses the helper code.
- The 19 BDD tests have no step definitions in the dataset: the model received only the Gherkin text.
