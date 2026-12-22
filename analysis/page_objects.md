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
