"""Reproduce the pinned offline migration from raw source, then compare behaviour.

This is a local regression of helper operations and the fixed recipe, not a
test of XiaoYi's model calling those operations or its runtime delegation.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
sys.path.insert(0, str(ROOT / "platform/xiaoyi-skill-adapter/scripts"))
sys.path.insert(0, str(ROOT / "platform/skill-migration-diagnose/scripts"))
import port_skill as tool
import analyze_skill as analysis


def invoke(script, arguments):
    result = subprocess.run([sys.executable, "-B", str(script)] + arguments, capture_output=True, timeout=30)
    return result.returncode, result.stdout, result.stderr


def main(output=None):
    output = output or REPO / "output/migration-assistants/regression"
    output.mkdir(parents=True, exist_ok=True)
    source = REPO / "code/ports/model-usage/source"
    manual = REPO / "code/ports/model-usage/platform/model-usage-xiaoyi"
    source_zip = output / "model-usage-source.zip"
    with ZipFile(source_zip, "w") as archive:
        for path in sorted(source.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                archive.write(path, "model-usage/" + path.relative_to(source).as_posix())
    inspection = analysis.inspect_package(str(source_zip))
    start = tool.start_migration(str(source_zip), str(output / "jobs"), "model-usage-regenerated")
    job = start["job_path"]
    tool.apply_model_usage_offline(job)
    sample = (manual / "assets/sample-cost.json").read_text(encoding="utf-8")
    tool.put_file(job, "assets/sample-cost.json", sample)
    candidate = Path(job) / "candidate"
    comparisons = []
    inputs = [
        ["--provider", "codex", "--mode", "all", "--format", "json"],
        ["--provider", "codex", "--mode", "current", "--format", "json"],
        ["--provider", "claude", "--mode", "all", "--format", "json"],
        ["--provider", "claude", "--mode", "current", "--format", "json"],
        ["--provider", "codex", "--mode", "current", "--model", "sample-fern-8f3n", "--format", "json"],
        ["--provider", "codex", "--mode", "all"],
        ["--provider", "codex", "--mode", "all", "--days", "365", "--format", "json"],
    ]
    for index, arguments in enumerate(inputs, 1):
        args = ["--input", str(candidate / "assets/sample-cost.json")] + arguments
        original = invoke(source / "scripts/model_usage.py", args)
        generated = invoke(candidate / "scripts/model_usage.py", args)
        reference = invoke(manual / "scripts/model_usage.py", args)
        comparisons.append({"id": f"R{index:02}", "arguments": arguments,
                            "sourceExit": original[0], "candidateExit": generated[0], "manualExit": reference[0],
                            "stdoutByteEqual": original[:2] == generated[:2] == reference[:2],
                            "candidateStdout": generated[1].decode("utf-8")})
    fixture = output / "bom-cost.json"
    fixture.write_bytes(b"\xef\xbb\xbf" + sample.encode("utf-8"))
    bom = invoke(candidate / "scripts/model_usage.py", ["--input", str(fixture), "--mode", "all", "--format", "json"])
    mismatch_path = output / "mismatch-cost.json"
    mismatch_path.write_text('{"provider":"claude","daily":[]}', encoding="utf-8")
    mismatch = invoke(candidate / "scripts/model_usage.py", ["--input", str(mismatch_path), "--provider", "codex"])
    missing = invoke(candidate / "scripts/model_usage.py", [])
    unit = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", str(candidate / "scripts"), "-p", "test_model_usage.py", "-v"], capture_output=True, timeout=30)
    result = tool.build_candidate(job)
    report = {
        "scope": "pinned source -> AST offline adaptation -> real ZIP -> local original/manual/generated behaviour comparison",
        "sourceZipSha256": inspection["sourceZipSha256"],
        "sourceScriptSha256": tool.PINNED_USAGE_SHA,
        "jobPath": job, "artifact": result, "comparisons": comparisons,
        "bomInputPassed": bom[0] == 0,
        "providerMismatchRejected": mismatch[0] != 0,
        "missingInputRejected": missing[0] != 0,
        "upstreamUnitExit": unit.returncode,
        "upstreamUnitLog": unit.stderr.decode("utf-8", errors="replace"),
        "xiaoyiModelOrchestration": "not-run", "systemXiaoyiDelegation": "not-run", "marketPublication": "not-submitted",
    }
    report["passed"] = all(item["stdoutByteEqual"] for item in comparisons) and report["bomInputPassed"] and report["providerMismatchRejected"] and report["missingInputRejected"] and unit.returncode == 0 and result["built"]
    tool.write_json(output / "model-usage-regression.json", report)
    print(json.dumps({"passed": report["passed"], "comparisons": len(comparisons), "upstreamUnitExit": unit.returncode, "artifact": result, "report": str(output / "model-usage-regression.json")}, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path)
    arguments = parser.parse_args()
    raise SystemExit(main(arguments.output_root.resolve() if arguments.output_root else None))
