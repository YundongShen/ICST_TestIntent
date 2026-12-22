# Refinement Layer experiments

Runs the Refinement Layer (`code/layers/intent`) on run 1 of the per-test-case extractions in
`analysis/extraction_experiments/results`. The Refinement Layer uses Qwen 3.5-27B, as in the paper
(local GPU, same setup as the extraction experiments; checks and rewrites run without thinking, as in the framework).

| Task | What | Input | Calls |
|---|---|---|---|
| check | Intent Checker once per extracted intent: complete, supported by the test, consistent | the six RQ1 configurations | 2 per test case |
| refine | Re-extract every intent that fails the check, with the checker's feedback, at most 2 times (framework default) | the three Qwen 3.5-27B workflows, after their check | 5 per re-extraction (Independent and Chain), 3 (Combined) |
| tune | Abstraction Tuner on 50 sampled intents (seed 20261222), all elements at level 1.0 (most general), adjacent activities may be merged; keeps the rewrite even when the tuner's own preservation check rejects it | Qwen 3.5-27B Independent | 2 per test case |

A task skips suites whose input is not there yet. Run the same command again after more extraction runs finish;
finished suites are skipped. A task is complete when it reports `0 waiting` and `98 of 98 present`.

## Commands (from the repository root)

Pilot (2 suites, after the extraction pilot):

```bash
python analysis/refinement_experiments/run_refinement.py check  --source Qwen3.5-27B/Independent --limit 2
python analysis/refinement_experiments/run_refinement.py refine --source Qwen3.5-27B/Independent --limit 2
```

Full runs:

```bash
# check: all six RQ1 configurations
for s in Qwen3.5-27B/Independent Qwen3.5-27B/Combined Qwen3.5-27B/Chain \
         DeepSeek-7B/Independent Gemini-2.5-Flash/Independent Gemini-3.1-Pro/Independent; do
  python analysis/refinement_experiments/run_refinement.py check --source $s
done
# refine: the three Qwen workflows (each after its check)
for s in Qwen3.5-27B/Independent Qwen3.5-27B/Combined Qwen3.5-27B/Chain; do
  python analysis/refinement_experiments/run_refinement.py refine --source $s
done
# tune: needs the complete Qwen 3.5-27B Independent run 1
python analysis/refinement_experiments/run_refinement.py tune --source Qwen3.5-27B/Independent
```

When to start: a task can start as soon as its input run reports 98 of 98 in the extraction experiments.
With one GPU, run these between the extraction runs; with two GPUs, run them next to the extraction runs.

## Output

`analysis/refinement_experiments/results/<check|refine|tune>/<Model>/<Workflow>/run1/<framework>/<suite>Intent.json`

Each test case keeps its intent(s), the check reports (`passed`, `complete`, `supported`, `consistent`, `issues`),
and `calls`: one entry per model call with the response, tokens, and time. Commit
`analysis/refinement_experiments/results/` to the same branch as the extraction results.
