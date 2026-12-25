# Extraction experiments

New extraction runs for RQ1. Every run extracts one test case per prompt (210 test cases from the 98 suites in
`code/slurm/test_suite_manifest.json`) with the current framework code, and records for every model call the raw
response, input and output tokens (output includes thinking tokens), and generation time.

| Part | What | Runs | Calls per run |
|---|---|---|---|
| A | Repeated runs: Qwen 3.5-27B, Independent Extraction | runs 1–5 | 630 |
| B | Free-text summary baseline: Qwen 3.5-27B, one summary per test case | runs 1–5 | 210 |
| C | Workflow × model: Gemini 2.5 Flash, Combined and Chained Extraction | run 1 each | 210 + 630 |
| D | The other five RQ1 configurations, one test case per prompt: Qwen 3.5-27B Combined and Chained; DeepSeek 7B, Gemini 2.5 Flash, Gemini 3.1 Pro with Independent Extraction | run 1 each | 210 + 630 + 630 + 630 + 630 |

Run 1 of part A and part D together give the six RQ1 configurations, extracted per test case from scratch.

## Setup

- GPU: Qwen 3.5-27B runs in BF16 with Hugging Face Transformers, as in the paper (about 60 GB of GPU memory;
  one 80 GB GPU). Settings: temperature 0.5, top_p 0.95, top_k 50, chat-template default thinking,
  16000 output tokens per call (thinking included). A Qwen reply keeps only the text after `</think>` as the answer;
  a reply that runs out of tokens before `</think>` gets an empty answer, and the thinking is kept in `usage`
  (`thinking`, `thinking_finished`). Local runs use the run number as the random seed.
- Weights: `Qwen/Qwen3.5-27B` in `code/model/models/Qwen3.5-27B` (or set `MODEL_PATH`);
  `deepseek-ai/deepseek-llm-7b-chat` in `code/model/models/deepseek-llm-7b-chat` (FP16, context 2048 tokens).
  A missing checkpoint is downloaded from Hugging Face on first use.
- Gemini: set `GOOGLE_API_KEY` (or `VERTEX_API_KEY`). With Vertex, Gemini 3.1 Pro also needs
  `GOOGLE_CLOUD_LOCATION=global`.
- Python: `pip install -r code/requirements.txt`.

## Commands (from the repository root)

Pilot first (2 suites), then check the JSON files under `results/`:

```bash
python analysis/extraction_experiments/run_extraction.py intent  --model qwen --mode independent --run 1 --limit 2
python analysis/extraction_experiments/run_extraction.py summary --model qwen --run 1 --limit 2
python analysis/extraction_experiments/run_extraction.py intent  --model gemini-2.5-flash --mode combined --run 1 --limit 2
python analysis/extraction_experiments/run_extraction.py intent  --model deepseek --mode independent --run 1 --limit 2
```

Full runs:

```bash
# A: repeated runs
for k in 1 2 3 4 5; do
  python analysis/extraction_experiments/run_extraction.py intent --model qwen --mode independent --run $k
done
# B: summary baseline
for k in 1 2 3 4 5; do
  python analysis/extraction_experiments/run_extraction.py summary --model qwen --run $k
done
# C: Gemini 2.5 Flash workflows
python analysis/extraction_experiments/run_extraction.py intent --model gemini-2.5-flash --mode combined --run 1
python analysis/extraction_experiments/run_extraction.py intent --model gemini-2.5-flash --mode chain --run 1
# D: the other five RQ1 configurations
python analysis/extraction_experiments/run_extraction.py intent --model qwen --mode combined --run 1
python analysis/extraction_experiments/run_extraction.py intent --model qwen --mode chain --run 1
python analysis/extraction_experiments/run_extraction.py intent --model deepseek --mode independent --run 1
python analysis/extraction_experiments/run_extraction.py intent --model gemini-2.5-flash --mode independent --run 1
python analysis/extraction_experiments/run_extraction.py intent --model gemini-3.1-pro-preview --mode independent --run 1
```

Order: the pilot, then C and the Gemini commands of D (API only), then A, D on the GPU, then B.

Each command ends with `... N of 98 present in ...`. If a suite failed, run the same command again: finished
suites are skipped. A run is complete when it reports 98 of 98.

## Output

`analysis/extraction_experiments/results/<Model>/<Independent|Combined|Chain|Summary>/run<k>/<framework>/<suite>Intent.json`

Same layout as `Data/LLM_Extraction`, plus per test case `raw_responses` and `usage` (one entry per call:
`input_tokens`, `output_tokens`, `thinking_tokens` for Gemini, `seconds` of generation, `wall_seconds`), and per
suite `run`, `seed`, `task`. Summary files hold `summary` instead of `objects`, `goals`, `activities`.

When all runs are done, commit `analysis/extraction_experiments/results/` to a new branch (not `main`) and push it.
