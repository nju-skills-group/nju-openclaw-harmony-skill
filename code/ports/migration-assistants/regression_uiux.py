"""UI/UX source-to-candidate validation using the packaged assistant tools.

Codex supplies source-derived edits; every package operation runs the actual
helper extracted from a frozen Skill ZIP. This does not simulate XiaoYi model
behaviour, platform delegation, import or marketplace review.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
OUT = REPO / "output/migration-assistants/uiux-validation"
SOURCE = REPO / "code/ports/ui-ux-pro-max/source-upstream/b2a05ec"
MANUAL = REPO / "code/ports/personal-xiaoyi/packages/ui-ux-pro-max-xiaoyi-0.2.0.zip"
NAMES = ("skill-migration-diagnose", "xiaoyi-skill-adapter")
FINAL_VERSION = "0.4.0"


def helper_path(directory, name):
    entry = "scripts/analyze_skill.py" if name == NAMES[0] else "scripts/port_skill.py"
    path = directory / name / entry
    return path if path.is_file() else directory / name / "scripts/migration_tools.py"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def extract_fixed(archive_path, destination):
    with ZipFile(archive_path) as archive:
        for entry in archive.infolist():
            parts = Path(entry.filename).parts
            if ".." in parts or Path(entry.filename).is_absolute() or "\\" in entry.filename:
                raise ValueError("unexpected path in fixed comparison package")
            if not entry.is_dir():
                target = destination / entry.filename
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(entry))


def freeze_tools(session, version):
    receipts = []
    for name in NAMES:
        archive = REPO / f"output/migration-assistants/{name}-{version}.zip"
        dest = session / "tools" / version
        extract_fixed(archive, dest)
        helper = helper_path(dest, name)
        receipts.append({"skill": name, "version": version, "zipSha256": sha(archive.read_bytes()),
                         "entrypoint": helper.relative_to(dest / name).as_posix(), "helperSha256": sha(helper.read_bytes())})
    return receipts


class Operations:
    def __init__(self, session, version):
        self.session, self.version = session, version
        self.transcript = session / "operations.jsonl"
        self.number = sum(1 for _ in self.transcript.open(encoding="utf-8")) if self.transcript.exists() else 0

    def call(self, skill, operation, **args):
        self.number += 1
        request = self.session / "requests" / f"{self.number:03}-{operation}.json"
        write_json(request, {"operation": operation, "args": args})
        helper = helper_path(self.session / "tools" / self.version, skill)
        process = subprocess.run([sys.executable, "-B", str(helper), str(request)], capture_output=True, timeout=30)
        result = json.loads(process.stdout.decode("utf-8"))
        response = self.session / "responses" / request.name
        write_json(response, result)
        with self.transcript.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"step": self.number, "skill": skill, "version": self.version, "operation": operation,
                                     "helperSha256": sha(helper.read_bytes()), "request": str(request.relative_to(self.session)),
                                     "response": str(response.relative_to(self.session)), "exit": process.returncode}, ensure_ascii=False) + "\n")
        if process.returncode or not result.get("ok"):
            raise RuntimeError(f"{operation}: {result}")
        return result["result"]


def probe(session, root, function, args, mode="package"):
    directory = session / "probes"
    request = directory / (uuid.uuid4().hex + ".json")
    write_json(request, {"root": str(root), "function": function, "args": args, "mode": mode})
    process = subprocess.run([sys.executable, "-B", str(ROOT / "uiux_validation/probe.py"), str(request)], cwd=str(session), capture_output=True, timeout=30)
    try:
        result = json.loads(process.stdout.decode("utf-8"))
    except (ValueError, UnicodeError):
        result = {"ok": False, "error": process.stderr.decode("utf-8", errors="replace")}
    result["processExit"] = process.returncode
    return result


def cases():
    domains = {"style": "minimalism dashboard", "color": "healthcare", "chart": "time series trend", "landing": "pricing conversion",
               "product": "SaaS analytics", "ux": "keyboard accessibility", "typography": "professional clean", "icons": "navigation arrow",
               "react": "rerender memo", "web": "form focus"}
    result = [{"id": "domain-" + name, "function": "search_design", "args": {"query": query, "domain": name}} for name, query in domains.items()]
    for stack in ("html-tailwind", "react", "nextjs", "astro", "vue", "nuxtjs", "nuxt-ui", "svelte", "swiftui", "react-native", "flutter", "shadcn", "jetpack-compose"):
        result.append({"id": "stack-" + stack, "function": "search_design", "args": {"query": "responsive accessibility state", "stack": stack}})
    for index, query in enumerate(("SaaS dashboard", "keyboard focus", "课程作业看板"), 1):
        result.append({"id": "auto-" + str(index), "function": "search_design", "args": {"query": query}})
    for index, args in enumerate((
        {"query": "SaaS analytics dashboard", "project_name": "Course Board"},
        {"query": "SaaS analytics dashboard", "project_name": "Course Board", "output_format": "ascii"},
        {"query": "healthcare clinic", "project_name": "Clinic"},
        {"query": "education course dashboard", "project_name": "Course Board", "export": True},
        {"query": "SaaS analytics dashboard", "project_name": "Course Board", "page": "overview", "export": True},
    ), 1):
        result.append({"id": "design-" + str(index), "function": "design_system", "args": args})
    return result


def prepare(tool_version="0.2.0", improved=False):
    session = OUT / ("session-" + uuid.uuid4().hex)
    session.mkdir(parents=True)
    provenance = read_json(SOURCE.parent / "source-manifest.json")
    with ZipFile(session / "source.zip", "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for item in sorted(provenance["files"], key=lambda item: item["path"]):
            data = (SOURCE / item["path"]).read_bytes()
            blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            if blob != item["expectedGitBlob"]:
                raise ValueError("source snapshot mismatch: " + item["path"])
            info = ZipInfo("ui-ux-pro-max/" + item["path"], date_time=(2026, 1, 22, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, data, compresslevel=9)
    shutil.copyfile(MANUAL, session / "manual.zip")
    extract_fixed(session / "manual.zip", session / "manual")
    tools = freeze_tools(session, tool_version)
    ops = Operations(session, tool_version)
    runtime = ops.call(NAMES[0], "probe_runtime")
    inventory = ops.call(NAMES[0], "inspect_package", archive_path=str(session / "source.zip"))
    write_json(session / "diagnosis.json", {"orchestrator": "Codex following the two Skill instructions locally; not XiaoYi model",
        "runtime": runtime, "inventory": inventory, "plan": {"preserve": ["all CSV", "core BM25", "design logic", "upstream license"],
        "implement": ["structured script entry", "package-compatible local imports", "platform manifest", "export content mapping"],
        "targetPending": ["system Xiaoyi execution/delegation", "actual platform file save", "routing", "market review"]}})
    job = ops.call(NAMES[1], "start_migration", archive_path=str(session / "source.zip"), workspace_path=str(session / "jobs"), target_name="ui-ux-pro-max-rebuilt")
    job_path = job["job_path"]
    for path, content in {
        "SKILL.md": (ROOT / "uiux_validation/target-skill.md").read_text(encoding="utf-8"),
        "module.json": json.dumps({"version": "0.1.1" if improved else "0.1.0", "availableOn": ["phone", "tablet", "pc", "cloudSandbox", "localSandbox"]}, indent=2),
        "scripts/__init__.py": "",
        "scripts/xiaoyi.py": (ROOT / "uiux_validation" / ("entry_v2.py" if improved else "entry_v1.py")).read_text(encoding="utf-8"),
    }.items():
        ops.call(NAMES[1], "put_file", job_path=job_path, relative_path=path, content=content)
    if improved:
        ops.call(NAMES[1], "adapt_local_imports", job_path=job_path, script_paths=["scripts/design_system.py", "scripts/search.py"])
    plan = {"scope": ["domain and stack search", "design system", "MASTER/page content export"], "excluded": [],
            "requirements": [{"capability": "source algorithms and CSV", "status": "implemented"}, {"capability": "Python execution from system Xiaoyi", "status": "unverified"}]}
    if improved:
        plan["preservePaths"] = ["data/", "scripts/core.py"]
    ops.call(NAMES[1], "set_plan", job_path=job_path, plan=plan)
    validation = ops.call(NAMES[1], "validate_candidate", job_path=job_path)
    artifact = ops.call(NAMES[1], "build_candidate", job_path=job_path)
    shutil.copyfile(artifact["zip_path"], session / "initial-candidate.zip")
    root = Path(job["candidate_path"])
    initial = [dict(case=case["id"], mode="package", **probe(session, root, case["function"], case["args"])) for case in (cases()[0], cases()[-1])]
    manual_root = session / "manual/ui-ux-pro-max"
    manual_edge = {"isolatedFile": probe(session, manual_root, "search_design", {"query": "dashboard"}, "file"),
                   "scriptpathPage": probe(session, manual_root, "design_system", {"query": "dashboard", "page": "overview"}, "scriptpath")}
    record = {"session": str(session), "job_path": job_path, "candidate_path": str(root), "toolsInitial": tools,
              "source": provenance, "sourceZipSha256": sha((session / "source.zip").read_bytes()),
              "manualZipSha256": sha((session / "manual.zip").read_bytes()), "initialValidation": validation,
              "initialArtifact": artifact, "initialSmoke": initial, "manualImportEdges": manual_edge,
              "systemXiaoyi": "not-run", "marketReview": "not-submitted"}
    if improved:
        record.update({"toolsFinal": tools, "finalToolVersion": tool_version, "finalArtifact": artifact})
        shutil.copyfile(artifact["zip_path"], session / "final-candidate.zip")
        shutil.copyfile(artifact["zip_path"], OUT / "ui-ux-pro-max-rebuilt-0.1.1.zip")
    write_json(session / "state.json", record)
    write_json(OUT / "latest.json", {"session": str(session)})
    print(json.dumps({"session": str(session), "initialStaticPassed": validation["passed"],
                      "initialSmoke": [{"case": item["case"], "ok": item["ok"], "errorType": item.get("errorType")} for item in initial],
                      "manualImportEdges": manual_edge}, ensure_ascii=True, indent=2))


def repair():
    session = Path(read_json(OUT / "latest.json")["session"])
    state = read_json(session / "state.json")
    state["toolsFinal"] = freeze_tools(session, FINAL_VERSION)
    state["finalToolVersion"] = FINAL_VERSION
    ops = Operations(session, FINAL_VERSION)
    job = state["job_path"]
    ops.call(NAMES[1], "adapt_local_imports", job_path=job, script_paths=["scripts/design_system.py", "scripts/search.py"])
    ops.call(NAMES[1], "put_file", job_path=job, relative_path="scripts/xiaoyi.py", content=(ROOT / "uiux_validation/entry_v2.py").read_text(encoding="utf-8"))
    module = read_json(Path(job) / "candidate/module.json")
    module["version"] = "0.1.1"
    ops.call(NAMES[1], "put_file", job_path=job, relative_path="module.json", content=json.dumps(module, ensure_ascii=False, indent=2))
    ops.call(NAMES[1], "set_plan", job_path=job, plan={"scope": ["domain and stack search", "design system", "MASTER/page content export"], "excluded": [],
        "preservePaths": ["data/", "scripts/core.py"],
        "requirements": [{"capability": "source algorithms and CSV", "status": "implemented"}, {"capability": "Python execution from system Xiaoyi", "status": "unverified"}]})
    artifact = ops.call(NAMES[1], "build_candidate", job_path=job)
    if not artifact["built"]:
        raise ValueError(artifact)
    shutil.copyfile(artifact["zip_path"], session / "final-candidate.zip")
    shutil.copyfile(artifact["zip_path"], OUT / "ui-ux-pro-max-rebuilt-0.1.1.zip")
    state["finalArtifact"] = artifact
    write_json(session / "state.json", state)
    print(json.dumps(artifact, ensure_ascii=False, indent=2))


def compare():
    session = Path(read_json(OUT / "latest.json")["session"])
    state = read_json(session / "state.json")
    candidate = Path(state["candidate_path"])
    manual = session / "manual/ui-ux-pro-max"
    rows = []
    for case in cases():
        original = probe(session, SOURCE, case["function"], case["args"], "source")
        reference = probe(session, manual, case["function"], case["args"])
        for mode in ("package", "scriptpath", "file"):
            generated = probe(session, candidate, case["function"], case["args"], mode)
            rows.append({"id": case["id"], "mode": mode, "args": case["args"],
                         "sourcePassed": original["ok"], "manualPassed": reference["ok"], "candidatePassed": generated["ok"],
                         "equal": original.get("result") == reference.get("result") == generated.get("result") and original["ok"] and reference["ok"] and generated["ok"],
                         "resultSha256": sha(json.dumps(generated.get("result"), ensure_ascii=False, sort_keys=True).encode()),
                         "failure": generated if not generated["ok"] else None})
        write_json(session / "results" / (case["id"] + ".json"), {"source": original, "manual": reference, "candidate": generated})
    negative = [
        ("empty-query", "search_design", {"query": " "}), ("non-text-query", "search_design", {"query": 1}),
        ("unknown-domain", "search_design", {"query": "test", "domain": "unknown"}), ("unknown-stack", "search_design", {"query": "test", "stack": "unknown"}),
        ("both-selectors", "search_design", {"query": "test", "domain": "ux", "stack": "react"}),
        ("zero-count", "search_design", {"query": "test", "max_results": 0}), ("bool-count", "search_design", {"query": "test", "max_results": True}),
        ("string-export", "design_system", {"query": "test", "export": "yes"}), ("bad-format", "design_system", {"query": "test", "output_format": "pdf"}),
        ("numeric-page", "design_system", {"query": "test", "page": 3}), ("empty-page", "design_system", {"query": "test", "page": ""}),
        ("invalid-project", "design_system", {"query": "test", "project_name": {"x": 1}}),
    ]
    errors = []
    for label, function, args in negative:
        result = probe(session, candidate, function, args, "file")
        errors.append({"id": label, "passed": not result["ok"] and result.get("errorType") == "ValueError", "actual": result})
    export_result = read_json(session / "results/design-5.json")["candidate"]["result"]
    exports = []
    for name, text in export_result["files"].items():
        parts = Path(name).parts
        if not name.startswith("design-system/") or ".." in parts or Path(name).is_absolute():
            raise ValueError("unexpected export destination")
        path = session / "delivered" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        exports.append({"path": str(path), "sha256": sha(path.read_bytes()), "roundtrip": path.read_text(encoding="utf-8") == text})
    cli_rows = []
    for label, arguments in (
        ("domain-json", ["healthcare", "--domain", "color", "--json"]),
        ("stack-json", ["responsive", "--stack", "react", "--json"]),
        ("design-markdown", ["SaaS dashboard", "--design-system", "--project-name", "Course Board", "--format", "markdown"]),
    ):
        outcomes = []
        for root in (SOURCE, manual, candidate):
            process = subprocess.run([sys.executable, "-X", "utf8", "-B", str(root / "scripts/search.py")] + arguments,
                                     cwd=str(session), capture_output=True, timeout=30)
            outcomes.append((process.returncode, process.stdout))
        cli_rows.append({"id": label, "passed": outcomes[0] == outcomes[1] == outcomes[2] and outcomes[0][0] == 0,
                         "stdoutSha256": sha(outcomes[2][1])})
    preserved = [{"path": path.relative_to(SOURCE).as_posix(), "same": path.read_bytes() == (candidate / path.relative_to(SOURCE)).read_bytes()}
                 for path in sorted((SOURCE / "data").rglob("*.csv"))]
    preserved += [{"path": name, "same": (SOURCE / name).read_bytes() == (candidate / name).read_bytes()} for name in ("LICENSE", "scripts/core.py")]
    ops = Operations(session, state["finalToolVersion"])
    data_file = "data/ui-reasoning.csv"
    content = (candidate / data_file).read_text(encoding="utf-8")
    ops.call(NAMES[1], "remove_file", job_path=state["job_path"], relative_path=data_file, reason="controlled missing-resource validation; restore after check")
    missing_check = ops.call(NAMES[1], "validate_candidate", job_path=state["job_path"])
    missing_probe = probe(session, candidate, "design_system", {"query": "dashboard"}, "file")
    ops.call(NAMES[1], "put_file", job_path=state["job_path"], relative_path=data_file, content=content)
    rebuilt = ops.call(NAMES[1], "build_candidate", job_path=state["job_path"])
    report = {"schemaVersion": "1.0", "orchestrator": "Codex local model-directed edits plus actual packaged Skill helper calls",
              "sourceCommit": state["source"]["commit"], "sourceZipSha256": state["sourceZipSha256"], "sourceAssembly": state["source"]["assembly"],
              "manualZipSha256": state["manualZipSha256"], "candidate": rebuilt,
              "positiveComparisons": rows, "negativeCases": errors, "preservedSourceFiles": preserved,
              "localExportFileRoundtrip": exports, "originalCliComparisons": cli_rows,
              "missingResourceCheck": {"validatorBlocked": not missing_check["passed"], "runtimeRejected": not missing_probe["ok"], "validator": missing_check, "runtime": missing_probe},
              "rebuildIdenticalAfterRestore": rebuilt.get("sha256") == state["finalArtifact"]["sha256"],
              "initialSmoke": state["initialSmoke"], "manualImportEdges": state["manualImportEdges"],
              "frozenExportClock": "2026-12-11 12:00:00, same clock injected in all three local implementations",
              "systemXiaoyiModelCalls": "not-run", "systemRuntimeDelegation": "not-run", "platformImport": "not-run", "marketReview": "not-submitted"}
    report["passed"] = all(row["equal"] for row in rows) and all(row["passed"] for row in errors) and all(row["same"] for row in preserved) and all(row["roundtrip"] for row in exports) and all(row["passed"] for row in cli_rows) and not missing_check["passed"] and not missing_probe["ok"] and report["rebuildIdenticalAfterRestore"]
    write_json(OUT / "uiux-regression.json", report)
    print(json.dumps({"passed": report["passed"], "positiveComparisons": len(rows), "equal": sum(row["equal"] for row in rows), "negativeCases": len(errors), "negativePassed": sum(row["passed"] for row in errors), "preservedFiles": len(preserved), "report": str(OUT / "uiux-regression.json")}, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


def audit():
    session = Path(read_json(OUT / "latest.json")["session"])
    state = read_json(session / "state.json")
    ops = Operations(session, state["finalToolVersion"])
    for name in ("SKILL.md", "module.json", "scripts/design_system.py", "scripts/search.py", "scripts/xiaoyi.py"):
        diff = ops.call(NAMES[1], "diff_file", job_path=state["job_path"], relative_path=name)
        path = session / "diffs" / (name.replace("/", "--") + ".diff")
        path.parent.mkdir(exist_ok=True)
        path.write_text(diff["diff"], encoding="utf-8")
    shutil.copyfile(session / "source.zip", OUT / "ui-ux-pro-max-upstream-b2a05ec.zip")
    distribution = read_json(REPO / "output/migration-assistants/manifest.json")
    receipts = []
    for entry in distribution["skills"]:
        executed = helper_path(session / "tools" / state["finalToolVersion"], entry["name"])
        key = executed.relative_to(session / "tools" / state["finalToolVersion"] / entry["name"]).as_posix()
        receipts.append({"skill": entry["name"], "distributedZipSha256": entry["zipSha256"],
                         "executedHelperSha256": sha(executed.read_bytes()),
                         "entrypoint": key, "distributedHelperMatchesExecuted": entry["files"][key] == sha(executed.read_bytes())})
    with ZipFile(session / "manual.zip") as archive:
        manual_rows = []
        for name in archive.namelist():
            if name.endswith("/"):
                continue
            current = REPO / "code/ports/ui-ux-pro-max/platform" / name
            manual_rows.append({"path": name, "sha256": sha(archive.read(name)),
                                "matchesWorkingManual": current.is_file() and current.read_bytes() == archive.read(name)})
    checks = {"helperDistribution": receipts, "manualFileAudit": manual_rows,
              "sourceArchive": str(OUT / "ui-ux-pro-max-upstream-b2a05ec.zip"),
              "sourceZipSha256": sha((session / "source.zip").read_bytes()),
              "candidateZipSha256": sha((OUT / "ui-ux-pro-max-rebuilt-0.1.1.zip").read_bytes())}
    checks["passed"] = all(row["distributedHelperMatchesExecuted"] for row in receipts) and all(row["matchesWorkingManual"] for row in manual_rows)
    write_json(OUT / "artifact-audit.json", checks)
    print(json.dumps({"auditPassed": checks["passed"], "manualFiles": len(manual_rows), "helpers": len(receipts)}))
    return 0 if checks["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["prepare", "migrate", "repair", "compare", "audit"])
    parser.add_argument("--output-root", type=Path)
    arguments = parser.parse_args()
    if arguments.output_root:
        OUT = arguments.output_root.resolve()
    result = {"prepare": prepare, "migrate": lambda: prepare(FINAL_VERSION, improved=True), "repair": repair, "compare": compare, "audit": audit}[arguments.stage]()
    raise SystemExit(result or 0)
