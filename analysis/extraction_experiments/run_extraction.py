"""Run extraction or free-text summaries over all 98 test suites, one test case per prompt.

Each call records its raw response, input and output tokens, and generation time. Finished suites are
skipped, so a stopped run can be started again with the same command.

Examples (run from the repository root):
  # Test Intent, Qwen 3.5-27B, Independent Extraction, run 1
  python analysis/extraction_experiments/run_extraction.py intent --model qwen --mode independent --run 1
  # Free-text summary baseline, Qwen 3.5-27B, run 1
  python analysis/extraction_experiments/run_extraction.py summary --model qwen --run 1
  # Gemini 2.5 Flash, Combined Extraction (needs GOOGLE_API_KEY or VERTEX_API_KEY)
  python analysis/extraction_experiments/run_extraction.py intent --model gemini-2.5-flash --mode combined --run 1
  # Pilot on the first 2 suites only
  python analysis/extraction_experiments/run_extraction.py intent --model qwen --mode independent --run 1 --limit 2

Output: analysis/extraction_experiments/results/<Model>/<Workflow or Summary>/run<k>/<framework>/<suite>Intent.json
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "code"
sys.path.insert(0, str(CODE))

MODELS = {  # --model -> (backend, folder name)
    "qwen": ("local", "Qwen3.5-27B"),
    "deepseek": ("local", "DeepSeek-7B"),
    "gemini-2.5-flash": ("api", "Gemini-2.5-Flash"),
    "gemini-3.1-pro-preview": ("api", "Gemini-3.1-Pro"),
}
WORKFLOWS = {"independent": "Independent", "combined": "Combined", "chain": "Chain"}

# Adapted from Data/Onboarding_Evaluation/Baseline_Generation_Prompt.md (Treatment B), one test case per prompt.
SUMMARY_PROMPT = """Below is one test case from a project's test suite, with the imports and shared setup it uses. Generate a natural language summary of the test case.

Use only what the test shows. Do not invent behavior that is not in the code. Write in English and use no emoji.

Test file: {file_name}

{source}"""


class MeteredService:
    """Pass calls to the model service and keep one usage record per call, in call order."""

    def __init__(self, service):
        self.service = service
        self.calls = []

    def __getattr__(self, name):
        return getattr(self.service, name)

    def infer(self, prompt, max_tokens=16000):
        record = {}
        self.calls.append(record)
        started = time.perf_counter()
        try:
            return self.service.infer(prompt, max_tokens=max_tokens)
        except Exception as error:
            record["error"] = f"{type(error).__name__}: {error}"
            raise
        finally:
            # Both services reset last_call at the start of a call and fill it after generation.
            record.update(getattr(self.service, "last_call", None) or {})
            record["wall_seconds"] = round(time.perf_counter() - started, 3)


def suites(limit=None):
    manifest = json.loads((CODE / "slurm" / "test_suite_manifest.json").read_text(encoding="utf-8"))
    paths = [ROOT / s["path"] for s in manifest["sources"]]
    assert len(paths) == 98 and all(p.exists() for p in paths)
    return paths[:limit] if limit else paths


def set_seed(seed):
    import random
    import numpy as np
    import torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def extract_intent(path, mode, service, max_tokens):
    from extract_for_comparison import run_suite
    metered = MeteredService(service)
    result = run_suite(path, mode=mode, service=metered, max_tokens=max_tokens)
    calls = iter(metered.calls)
    for case in result["test_cases"]:
        case["usage"] = [next(calls) for _ in case["raw_responses"]]
    assert next(calls, None) is None
    return result


def summarize(path, service, max_tokens):
    from layers.input import InputPipeline
    metered = MeteredService(service)
    records = []
    for raw in InputPipeline.as_records(InputPipeline().run(str(path))):
        prompt = SUMMARY_PROMPT.format(file_name=path.name, source=raw["content"])
        try:
            response, error = metered.infer(prompt, max_tokens=max_tokens), None
        except Exception as exc:
            response, error = "", f"{type(exc).__name__}: {exc}"
        records.append({"test_case": raw["test_case_id"], "summary": response,
                        "raw_responses": [{"response": response} if error is None else {"response": None, "error": error}],
                        "usage": [metered.calls[-1]]})
    return {"test_case_id": "tc_" + path.stem, "source_file": str(path.relative_to(ROOT)),
            "framework": path.parent.name, "extraction_timestamp": datetime.now(timezone.utc).isoformat(),
            "extract_mode": "summary", "model": getattr(service, "model_name", None),
            "max_tokens": max_tokens, "test_cases": records}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("task", choices=("intent", "summary"))
    parser.add_argument("--model", choices=sorted(MODELS), required=True)
    parser.add_argument("--mode", choices=sorted(WORKFLOWS), default="independent")
    parser.add_argument("--run", type=int, default=1, help="run number; local models use it as the random seed")
    parser.add_argument("--max-tokens", type=int, default=16000)
    parser.add_argument("--limit", type=int, help="only the first N suites (pilot)")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "results")
    args = parser.parse_args(argv)

    backend, folder = MODELS[args.model]
    os.environ["INFERENCE_BACKEND"] = backend
    os.environ["MODEL_TYPE" if backend == "local" else "GEMINI_MODEL"] = args.model
    from model.service_factory import get_inference_backend
    service = get_inference_backend(backend)
    if backend == "local":
        set_seed(args.run)

    label = "Summary" if args.task == "summary" else WORKFLOWS[args.mode]
    target_dir = args.out / folder / label / f"run{args.run}"
    done = failed = 0
    for path in suites(args.limit):
        target = target_dir / path.parent.name / f"{path.stem}Intent.json"
        if target.exists():
            continue
        try:
            if args.task == "summary":
                result = summarize(path, service, args.max_tokens)
            else:
                result = extract_intent(path, args.mode, service, args.max_tokens)
        except Exception as error:
            failed += 1
            print(f"FAILED {path.relative_to(ROOT)}: {type(error).__name__}: {error}", flush=True)
            continue
        result.update(run=args.run, seed=args.run if backend == "local" else None, task=args.task)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(target)
        done += 1
        print(f"done {target.relative_to(args.out)}", flush=True)
    total = len(list(target_dir.glob("*/*.json")))
    print(f"{done} suites written now, {failed} failed, {total} of {len(suites(args.limit))} present in {target_dir}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
