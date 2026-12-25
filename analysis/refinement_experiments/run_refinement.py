"""Evaluate the Refinement Layer on the per-test-case extraction runs (analysis/extraction_experiments/results).

Tasks:
  check   Intent Checker only: validate each extracted intent once (complete / supported / consistent).
  refine  Intent Checker + re-extraction with the checker's feedback, at most 2 times (the framework default).
          Starts from the extraction and its `check` report.
  tune    Abstraction Tuner: rewrite 50 sampled intents at the most general level (all elements at 1.0,
          adjacent activities may be merged) and keep the tuner's own preservation check.

Suites whose extraction file is not there yet are skipped; run the same command again later.
Finished suites are skipped too, so a stopped run can be started again.

Examples (run from the repository root):
  python analysis/refinement_experiments/run_refinement.py check  --source Qwen3.5-27B/Independent
  python analysis/refinement_experiments/run_refinement.py refine --source Qwen3.5-27B/Independent
  python analysis/refinement_experiments/run_refinement.py tune   --source Qwen3.5-27B/Independent
Output: analysis/refinement_experiments/results/<task>/<Model>/<Workflow>/run1/<framework>/<suite>Intent.json
"""
import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "code"
sys.path.insert(0, str(CODE))

HERE = Path(__file__).resolve().parent
EXTRACTIONS = ROOT / "analysis" / "extraction_experiments" / "results"
WORKFLOW_MODES = {"Independent": "independent", "Combined": "combined", "Chain": "chain"}
TUNE_LEVELS = {"objects": 1.0, "goals": 1.0, "activities": 1.0}
TUNE_SAMPLE, SEED, MAX_REEXTRACT = 50, 20261222, 2


class MeteredService:
    """Pass calls to the model service; keep one record per call (response, tokens, time), in call order."""

    def __init__(self, service):
        self.service = service
        self.calls = []

    def __getattr__(self, name):
        return getattr(self.service, name)

    def _call(self, method, prompt, max_tokens):
        record = {}
        self.calls.append(record)
        started = time.perf_counter()
        try:
            record["response"] = method(prompt, max_tokens=max_tokens)
            return record["response"]
        except Exception as error:
            record["error"] = f"{type(error).__name__}: {error}"
            raise
        finally:
            record.update(getattr(self.service, "last_call", None) or {})
            record["wall_seconds"] = round(time.perf_counter() - started, 3)

    def infer(self, prompt, max_tokens=16000):
        return self._call(self.service.infer, prompt, max_tokens)

    def infer_no_thinking(self, prompt, max_tokens=16000):
        method = getattr(self.service, "infer_no_thinking", None) or self.service.infer
        return self._call(method, prompt, max_tokens)

    def take(self):
        calls, self.calls = self.calls, []
        return calls


def set_seed(seed):
    import numpy as np
    import torch
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def sources_by_case(suite_path):
    from layers.input import InputPipeline
    return {raw["test_case_id"]: raw["content"]
            for raw in InputPipeline.as_records(InputPipeline().run(str(suite_path)))}


def intent_of(case):
    return {name: list(case.get(name) or []) for name in ("objects", "goals", "activities")}


def report_dict(report):
    return report.as_dict()


def check_suite(extraction, sources, service):
    from layers.intent.semantic_validator import SemanticValidator
    validator = SemanticValidator(service=service)
    cases = []
    for case in extraction["test_cases"]:
        try:
            report, error = report_dict(validator.validate(intent_of(case), sources[case["test_case"]])), None
        except Exception as exc:
            report, error = None, f"{type(exc).__name__}: {exc}"
        cases.append({"test_case": case["test_case"], "intent": intent_of(case), "check": report,
                      "error": error, "calls": service.take()})
    return cases


def refine_suite(extraction, sources, service, mode, checks):
    from layers.extract import ExtractLayer
    from layers.intent.semantic_validator import SemanticValidator, ValidationReport
    validator = SemanticValidator(service=service)
    extract = ExtractLayer(mode, service=service, max_tokens=16000)
    cases = []
    for case in extraction["test_cases"]:
        source, current = sources[case["test_case"]], intent_of(case)
        first = checks[case["test_case"]]
        report = ValidationReport(first["complete"], first["supported"], first["consistent"], first["issues"])
        attempts, error = [], None
        try:
            while not report.passed and len(attempts) < MAX_REEXTRACT:
                result = extract.process({"content": source, "extraction_feedback": report.feedback()})
                current = intent_of(result)
                report = validator.validate(current, source)
                attempts.append({"intent": current, "check": report_dict(report)})
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
        cases.append({"test_case": case["test_case"], "initial_intent": intent_of(case), "initial_check": first,
                      "reextractions": attempts, "final_intent": current, "final_passed": report.passed,
                      "error": error, "calls": service.take()})
    return cases


def tune_case(case, service):
    from layers.intent.granularity_adjuster import GranularityAdjuster
    from layers.json_utils import parse_json
    adjuster = GranularityAdjuster(service=service)
    original = intent_of(case)
    try:
        tuned = adjuster.adjust(original, levels=TUNE_LEVELS, merge_activities=True)
        rewritten, preserved, error = intent_of(tuned), True, None
    except Exception as exc:
        # The tuner raises when its own preservation check fails; keep its rewrite for the human judgment.
        error, preserved = f"{type(exc).__name__}: {exc}", False
        first = service.calls[0].get("response") if service.calls else None
        parsed = parse_json(first or "", ("objects", "goals", "activities")) or {}
        rewritten = {name: [str(v) for v in parsed.get(name) or []] for name in original}
    return {"test_case": case["test_case"], "levels": TUNE_LEVELS, "original": original, "rewritten": rewritten,
            "tuner_preserved": preserved, "error": error, "calls": service.take()}


def suites():
    manifest = json.loads((CODE / "slurm" / "test_suite_manifest.json").read_text(encoding="utf-8"))
    return [ROOT / s["path"] for s in manifest["sources"]]


def tune_sample(source_dir):
    """50 test cases with all three elements nonempty, drawn with a fixed seed from the complete run."""
    files = sorted(source_dir.glob("*/*.json"))
    if len(files) != 98:
        return None
    pool = []
    for f in files:
        for case in json.loads(f.read_text(encoding="utf-8"))["test_cases"]:
            if all(intent_of(case).values()):
                pool.append((f.parent.name, f.name, case["test_case"]))
    return set(random.Random(SEED).sample(sorted(pool), TUNE_SAMPLE))


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("task", choices=("check", "refine", "tune"))
    parser.add_argument("--source", required=True, help="<Model>/<Workflow> under the extraction results, e.g. Qwen3.5-27B/Independent")
    parser.add_argument("--run", type=int, default=1, help="extraction run to refine")
    parser.add_argument("--model", default="qwen", choices=("qwen",), help="model of the Refinement Layer (paper: Qwen 3.5-27B)")
    parser.add_argument("--limit", type=int, help="only the first N suites (pilot)")
    args = parser.parse_args(argv)

    source_dir = EXTRACTIONS / args.source / f"run{args.run}"
    workflow = Path(args.source).name
    if args.task == "refine" and not args.source.startswith("Qwen3.5-27B/"):
        parser.error("refine re-extracts with Qwen 3.5-27B, so --source must be a Qwen3.5-27B workflow")
    sample = None
    if args.task == "tune":
        sample = tune_sample(source_dir)
        if sample is None:
            print(f"waiting: {source_dir} is not complete (98 suites); run tune after the extraction run finishes")
            return 1

    os.environ["INFERENCE_BACKEND"], os.environ["MODEL_TYPE"] = "local", args.model
    from model.service_factory import get_inference_backend
    service = MeteredService(get_inference_backend("local"))
    set_seed(1)

    target_dir = HERE / "results" / args.task / args.source / f"run{args.run}"
    paths = suites()[: args.limit] if args.limit else suites()
    written = waiting = 0
    for path in paths:
        name = f"{path.stem}Intent.json"
        source_file = source_dir / path.parent.name / name
        target = target_dir / path.parent.name / name
        if target.exists():
            continue
        if not source_file.exists():
            waiting += 1
            continue
        extraction = json.loads(source_file.read_text(encoding="utf-8"))
        sources = sources_by_case(path)
        if args.task == "check":
            cases = check_suite(extraction, sources, service)
        elif args.task == "refine":
            check_file = HERE / "results" / "check" / args.source / f"run{args.run}" / path.parent.name / name
            if not check_file.exists():
                waiting += 1
                continue
            checks = {c["test_case"]: c["check"] for c in json.loads(check_file.read_text(encoding="utf-8"))["test_cases"]}
            if any(v is None for v in checks.values()):
                print(f"skip {path.name}: a check in {check_file} failed; rerun check for it first")
                continue
            cases = refine_suite(extraction, sources, service, WORKFLOW_MODES[workflow], checks)
        else:
            chosen = [c for c in extraction["test_cases"] if (path.parent.name, name, c["test_case"]) in sample]
            cases = [tune_case(c, service) for c in chosen]
        result = {"task": args.task, "source": f"{args.source}/run{args.run}", "suite": str(path.relative_to(ROOT)),
                  "refinement_model": "Qwen3.5-27B", "max_reextract": MAX_REEXTRACT if args.task == "refine" else None,
                  "test_cases": cases}
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(target)
        written += 1
        print(f"done {target.relative_to(HERE)}", flush=True)
    present = len(list(target_dir.glob("*/*.json")))
    print(f"{written} suites written now, {waiting} waiting for their input, {present} of {len(paths)} present in {target_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
