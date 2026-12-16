"""Migration workspace, source adaptation and candidate packaging operations.

Source code is inspected with AST, never imported or executed by these helpers.
Business test execution uses the host's actual sandbox separately. This module
does not provide an OS sandbox or create missing platform capabilities.
"""

import ast
import difflib
import hashlib
import json
import re
import stat
import sys
import uuid
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

MAX_FILES = 2000
MAX_TOTAL = 50 * 1024 * 1024
MAX_FILE = 8 * 1024 * 1024
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z")
ENVIRONMENTS = {"phone", "tablet", "pc", "cloud", "cloudSandbox", "localSandbox", "wearable", "car", "tv"}
PINNED_USAGE_SHA = "cd13c65d9d10faaff20bdf40d5f45f6d26a29dacc3e13d8a1e481a3a8a0f4874"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def relative(value):
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise ValueError("use a non-empty portable relative path")
    parts = value.split("/")
    if any(part in ("", ".", "..") for part in parts) or value.startswith("/"):
        raise ValueError("unsafe relative path")
    if any(part.endswith((" ", ".")) or any(ord(char) < 32 for char in part) for part in parts):
        raise ValueError("ambiguous path")
    return PurePosixPath(value)


def child(root, value):
    root = Path(root).resolve()
    target = root.joinpath(*relative(value).parts)
    if target.is_symlink() or root not in target.resolve().parents:
        raise ValueError("path escapes the migration area")
    return target


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field: " + key)
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def archive_files(archive_path):
    path = Path(archive_path)
    if not path.is_file() or path.stat().st_size > MAX_TOTAL:
        raise ValueError("source archive missing or exceeds 50 MiB")
    result, seen, size = {}, set(), 0
    with ZipFile(path) as archive:
        if len(archive.infolist()) > MAX_FILES:
            raise ValueError("archive has too many entries")
        for info in archive.infolist():
            raw = info.filename[:-1] if info.is_dir() else info.filename
            relative(raw)
            key = raw.casefold()
            if key in seen:
                raise ValueError("duplicate or case-colliding archive path")
            seen.add(key)
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode) or info.flag_bits & 1:
                raise ValueError("symlinks and encrypted members are unsupported")
            if info.is_dir():
                continue
            size += info.file_size
            if info.file_size > MAX_FILE or size > MAX_TOTAL:
                raise ValueError("uncompressed archive exceeds limits")
            result[raw] = archive.read(info)
    if not result:
        raise ValueError("empty archive")
    return result


def choose_source(files, skill_path=None):
    choices = sorted(name for name in files if PurePosixPath(name).name == "SKILL.md")
    if skill_path is None:
        if len(choices) != 1:
            raise ValueError("select skill_path from: " + json.dumps(choices, ensure_ascii=False))
        skill_path = choices[0]
    if skill_path not in choices:
        raise ValueError("skill_path is not a SKILL.md in this archive")
    prefix = skill_path[:-len("SKILL.md")]
    return {name[len(prefix):]: data for name, data in files.items() if name.startswith(prefix)}


def header_values(text):
    """Extract simple top-level scalars; not a complete YAML validator."""
    normal = text.lstrip("\ufeff").replace("\r\n", "\n")
    match = re.match(r"\A---\n(.*?)\n---(?:\n|$)", normal, re.S)
    if not match:
        raise ValueError("SKILL.md frontmatter missing")
    values = {}
    for line in match[1].splitlines():
        field = re.fullmatch(r"([a-zA-Z][a-zA-Z0-9_-]*):\s*(.*)", line)
        if not field:
            continue
        key, value = field.groups()
        if key in values:
            raise ValueError("duplicate top-level frontmatter field: " + key)
        if value.startswith('"'):
            try:
                value = json.loads(value)
            except ValueError:
                value = None
        elif value.startswith("'") and value.endswith("'"):
            value = value[1:-1].replace("''", "'")
        elif not value or value[0] in "|>{[&*!":
            value = None
        values[key] = value
    return values


def inventory(files):
    local = {PurePosixPath(name).stem for name in files if name.endswith(".py")}
    local.update(PurePosixPath(name).parts[0] for name in files if "/" in name)
    stdlib = getattr(sys, "stdlib_module_names", set())
    python = []
    for name, data in sorted(files.items()):
        if not name.endswith(".py"):
            continue
        record = {"path": name, "imports": [], "functions": [], "syntax": "passed"}
        try:
            tree = ast.parse(data.decode("utf-8-sig"), filename=name)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        record["imports"].append({"module": alias.name, "kind": "local" if root in local else "stdlib" if root in stdlib else "external-or-unknown"})
                elif isinstance(node, ast.ImportFrom):
                    root = (node.module or "").split(".")[0]
                    kind = "local" if node.level or root in local else "stdlib" if root in stdlib else "external-or-unknown"
                    record["imports"].append({"module": "." * node.level + (node.module or ""), "kind": kind})
            record["functions"] = [node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        except (UnicodeError, SyntaxError) as error:
            record["syntax"] = "failed"
            record["diagnostic"] = str(error)
        python.append(record)
    try:
        source_header = header_values(files["SKILL.md"].decode("utf-8-sig"))
    except (ValueError, UnicodeError, KeyError) as error:
        source_header = {"diagnostic": str(error)}
    return {
        "files": [{"path": name, "bytes": len(data), "sha256": digest(data)} for name, data in sorted(files.items())],
        "frontmatterScalars": source_header,
        "python": python,
        "licenseFiles": [name for name in files if PurePosixPath(name).name.upper().startswith(("LICENSE", "COPYING", "NOTICE"))],
        "analysisLimit": "static AST and simple frontmatter scalars only; no source execution, full YAML validation or semantic equivalence proof",
    }


def probe_runtime():
    return {"pythonVersion": sys.version.split()[0], "zipfile": True, "ast": True,
            "scope": "this helper's execution environment only", "systemXiaoyiRouting": "unverified"}




def start_migration(archive_path, workspace_path, target_name, skill_path=None):
    if not isinstance(target_name, str) or len(target_name) > 64 or not NAME.fullmatch(target_name):
        raise ValueError("invalid target_name")
    files = choose_source(archive_files(archive_path), skill_path)
    # Do not copy credential stores, Git internals or interpreter caches into a package.
    for name in files:
        if any(part in {".git", "__pycache__", ".env"} or part.endswith(".pyc") or part.startswith(".env.") for part in PurePosixPath(name).parts):
            raise ValueError("remove non-runtime or credential files from source archive: " + name)
    workspace = Path(workspace_path).resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    job = workspace / ("migration-" + uuid.uuid4().hex)
    job.mkdir()
    for area in ("source", "candidate", "companion", "output"):
        (job / area).mkdir()
    for area in ("source", "candidate"):
        for name, data in files.items():
            path = child(job / area, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    state = {"schemaVersion": "2.0", "targetName": target_name,
             "sourceZipSha256": digest(Path(archive_path).read_bytes()),
             "sourceFiles": {name: digest(data) for name, data in files.items()},
             "plan": None, "edits": []}
    write_json(job / "migration.json", state)
    return {"job_path": str(job), "candidate_path": str(job / "candidate"), "inventory": inventory(files)}


def job_state(job_path):
    job = Path(job_path).resolve()
    state = read_json(job / "migration.json")
    if state.get("schemaVersion") != "2.0":
        raise ValueError("not a supported migration job")
    source = job / "source"
    actual = {path.relative_to(source).as_posix(): digest(path.read_bytes()) for path in source.rglob("*") if path.is_file()}
    if actual != state["sourceFiles"]:
        raise ValueError("original source snapshot has changed")
    return job, state


def read_file(job_path, relative_path, area="candidate"):
    job, _ = job_state(job_path)
    if area not in {"source", "candidate", "companion"}:
        raise ValueError("invalid area")
    path = child(job / area, relative_path)
    if path.stat().st_size > MAX_FILE:
        raise ValueError("file too large")
    return {"path": relative_path, "area": area, "content": path.read_text(encoding="utf-8-sig")}


def put_file(job_path, relative_path, content, area="candidate"):
    job, state = job_state(job_path)
    if area not in {"candidate", "companion"} or not isinstance(content, str):
        raise ValueError("write only text to candidate or companion")
    encoded = content.encode("utf-8")
    if len(encoded) > MAX_FILE:
        raise ValueError("file too large")
    path = child(job / area, relative_path)
    before = path.read_bytes() if path.exists() else None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded)
    state["edits"].append({"area": area, "path": relative_path, "before": digest(before) if before is not None else None, "after": digest(encoded)})
    write_json(job / "migration.json", state)
    return {"path": str(path), "sha256": digest(encoded)}


def remove_file(job_path, relative_path, reason):
    job, state = job_state(job_path)
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("removal requires a migration reason")
    path = child(job / "candidate", relative_path)
    before = path.read_bytes()
    path.unlink()
    state["edits"].append({"area": "candidate", "path": relative_path, "before": digest(before), "after": None, "reason": reason})
    write_json(job / "migration.json", state)
    return {"removed": relative_path, "reason": reason}


def set_plan(job_path, plan):
    job, state = job_state(job_path)
    if not isinstance(plan, dict) or not isinstance(plan.get("scope"), list) or not plan["scope"]:
        raise ValueError("plan requires a non-empty scope list")
    if not isinstance(plan.get("requirements"), list) or not isinstance(plan.get("excluded", []), list):
        raise ValueError("plan requirements and excluded must be lists")
    for requirement in plan["requirements"]:
        if not isinstance(requirement, dict) or not requirement.get("capability") or requirement.get("status") not in {"implemented", "unverified", "missing"}:
            raise ValueError("requirement needs capability and implemented/unverified/missing status")
    protected = plan.get("preservePaths", [])
    if not isinstance(protected, list) or any(not isinstance(item, str) for item in protected):
        raise ValueError("preservePaths must be a list of source paths or directory prefixes")
    for prefix in protected:
        relative(prefix[:-1] if prefix.endswith("/") else prefix)
        if not any(name.startswith(prefix) if prefix.endswith("/") else name == prefix for name in state["sourceFiles"]):
            raise ValueError("preservePaths does not identify source files: " + prefix)
    state["plan"] = plan
    write_json(job / "migration.json", state)
    return {"plan": plan, "targetValidation": "not-run"}


def candidate_files(job):
    root = job / "candidate"
    result = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("candidate contains a symlink")
        if path.is_file():
            name = path.relative_to(root).as_posix()
            relative(name)
            if any(part in {".git", "__pycache__", ".env"} or part.startswith(".env.") or part.endswith(".pyc") for part in PurePosixPath(name).parts):
                raise ValueError("unexpected credential or generated file: " + name)
            result[name] = path.read_bytes()
    if len(result) > MAX_FILES or sum(map(len, result.values())) > MAX_TOTAL or any(len(data) > MAX_FILE for data in result.values()):
        raise ValueError("candidate exceeds package limits")
    return result


def validate_candidate(job_path):
    job, state = job_state(job_path)
    files = candidate_files(job)
    errors, warnings = [], []
    for required in ("SKILL.md", "module.json"):
        if required not in files:
            errors.append("missing " + required)
    try:
        header = header_values(files.get("SKILL.md", b"").decode("utf-8-sig"))
        if header.get("name") != state["targetName"]:
            errors.append("target name and SKILL.md name differ")
        description = header.get("description")
        if not isinstance(description, str) or not description.strip() or len(description) > (512 if any(ord(c) > 127 for c in description) else 1024):
            errors.append("description must be a supported non-empty scalar within character budget")
    except (ValueError, UnicodeError) as error:
        errors.append(str(error))
    try:
        module = json.loads(files.get("module.json", b"").decode("utf-8-sig"), object_pairs_hook=unique_object)
        if not isinstance(module, dict) or not isinstance(module.get("version"), str) or not VERSION.fullmatch(module["version"]):
            raise ValueError("invalid stable semantic version")
        locations = module.get("availableOn", [])
        if not isinstance(locations, list) or any(not isinstance(location, str) or location not in ENVIRONMENTS for location in locations):
            raise ValueError("invalid availableOn")
        dependencies = module.get("toolDependencies", [])
        if not isinstance(dependencies, list) or any(not isinstance(item, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", item) for item in dependencies):
            raise ValueError("invalid toolDependencies")
        if set(dependencies) & {"exec", "invoke", "read", "write", "web_search", "web_fetch", "load_skill"}:
            raise ValueError("built-in tools do not belong in toolDependencies")
    except (ValueError, UnicodeError) as error:
        module = {}
        errors.append(str(error))
    for script in inventory(files)["python"]:
        if script["syntax"] == "failed":
            errors.append(script["path"] + ": " + script["diagnostic"])
    for name, source_hash in state["sourceFiles"].items():
        if PurePosixPath(name).name.upper().startswith(("LICENSE", "COPYING", "NOTICE")) and (name not in files or digest(files[name]) != source_hash):
            errors.append("preserve upstream notice unchanged: " + name)
    if not state["plan"]:
        errors.append("migration scope and requirements plan not recorded")
    else:
        for prefix in state["plan"].get("preservePaths", []):
            for name, source_hash in state["sourceFiles"].items():
                matches = name.startswith(prefix) if prefix.endswith("/") else name == prefix
                if matches and (name not in files or digest(files[name]) != source_hash):
                    errors.append("preserve declared source resource unchanged: " + name)
        for requirement in state["plan"]["requirements"]:
            if requirement["status"] == "missing":
                errors.append("required implementation missing: " + requirement["capability"])
            elif requirement["status"] == "unverified":
                warnings.append("target capability unverified: " + requirement["capability"])
    changed = []
    for name in sorted(set(files) | set(state["sourceFiles"])):
        current_hash = digest(files[name]) if name in files else None
        before_hash = state["sourceFiles"].get(name)
        if current_hash != before_hash:
            changed.append({"path": name, "sourceSha256": before_hash, "candidateSha256": current_hash})
    return {"passed": not errors, "errors": errors, "warnings": warnings, "changes": changed,
            "checks": ["portable paths", "file limits", "simple metadata scalars", "module JSON", "Python AST syntax", "upstream license bytes", "declared resource preservation", "declared implementation blockers"],
            "notChecked": ["full YAML Schema", "resource reachability", "semantic equivalence", "runtime and dependency availability", "system Xiaoyi routing", "market review"],
            "version": module.get("version")}


def build_candidate(job_path):
    job, state = job_state(job_path)
    report = validate_candidate(job_path)
    if not report["passed"]:
        return {"built": False, "validation": report}
    files = candidate_files(job)
    output = job / "output" / (state["targetName"] + "-" + report["version"] + ".zip")
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(state["targetName"] + "/" + name, date_time=(2026, 12, 11, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, data, compresslevel=9)
    manifest = {"sourceZipSha256": state["sourceZipSha256"], "targetName": state["targetName"],
                "zipSha256": digest(output.read_bytes()), "files": {name: digest(data) for name, data in sorted(files.items())},
                "plan": state["plan"], "validation": report, "targetExecution": "not-run", "marketPublication": "not-submitted"}
    write_json(job / "output" / "manifest.json", manifest)
    return {"built": True, "zip_path": str(output), "manifest_path": str(job / "output" / "manifest.json"), "companion_path": str(job / "companion"), "sha256": manifest["zipSha256"], "targetExecution": "not-run"}


def diff_file(job_path, relative_path):
    job, _ = job_state(job_path)
    source = child(job / "source", relative_path)
    target = child(job / "candidate", relative_path)
    before = source.read_text(encoding="utf-8-sig").splitlines(keepends=True) if source.exists() else []
    after = target.read_text(encoding="utf-8-sig").splitlines(keepends=True) if target.exists() else []
    return {"diff": "".join(difflib.unified_diff(before, after, fromfile="source/" + relative_path, tofile="candidate/" + relative_path))}


def adapt_local_imports(job_path, script_paths):
    """Adapt same-directory `from module import ...` at all nesting levels.

    Only complete-line ImportFrom statements are changed. Existing package
    guards are left alone, so the operation is idempotent. No source is run.
    """
    job, _ = job_state(job_path)
    if not isinstance(script_paths, list) or len(script_paths) > 100:
        raise ValueError("script_paths must be a list of at most 100 Python files")
    changes = []
    for relative_path in script_paths:
        path = child(job / "candidate", relative_path)
        if path.suffix != ".py":
            raise ValueError("adapt only Python scripts")
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=relative_path)
        parents = {item: parent for parent in ast.walk(tree) for item in ast.iter_child_nodes(parent)}
        local = {item.stem for item in path.parent.glob("*.py") if item.stem != "__init__"}
        lines = source.splitlines(keepends=True)
        edits = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ImportFrom) or node.level or not node.module or node.module.split(".")[0] not in local:
                continue
            parent = parents.get(node)
            guarded = False
            while parent is not None:
                if isinstance(parent, ast.If) and isinstance(parent.test, ast.Name) and parent.test.id == "__package__":
                    guarded = True
                    break
                parent = parents.get(parent)
            if guarded:
                continue
            first, last = node.lineno - 1, node.end_lineno
            indent = lines[first][:node.col_offset]
            trailing = lines[last - 1][node.end_col_offset:].strip()
            if indent.strip() or (trailing and not trailing.startswith("#")):
                raise ValueError("split inline import into its own line before adapting: " + relative_path)
            absolute = ast.unparse(node)
            relative_node = ast.ImportFrom(module=node.module, names=node.names, level=1)
            package = ast.unparse(relative_node)
            replacement = (indent + "if __package__:\n" + indent + "    " + package + "\n" +
                           indent + "else:\n" + indent + "    " + absolute + "\n")
            edits.append((first, last, replacement))
        for first, last, replacement in sorted(edits, reverse=True):
            lines[first:last] = [replacement]
        if edits:
            transformed = "".join(lines)
            ast.parse(transformed, filename=relative_path)
            put_file(job_path, relative_path, transformed)
        changes.append({"path": relative_path, "adaptedImports": len(edits)})
    return {"changes": changes, "sourceExecution": "not-run", "runtimeValidation": "required separately"}


def apply_model_usage_offline(job_path):
    """Reproduce the project's specific, pinned CodexBar offline adaptation."""
    job, state = job_state(job_path)
    script = child(job / "source", "scripts/model_usage.py").read_bytes()
    if digest(script) != PINNED_USAGE_SHA:
        raise ValueError("recipe is for the project's fixed upstream model_usage.py only; use model-directed adaptation for another version")
    tree = ast.parse(script.decode("utf-8"))
    replacement = ast.parse('''def load_payload(input_path: str, provider: str) -> Dict[str, Any]:
    if input_path == "-":
        raw = sys.stdin.buffer.read().decode("utf-8-sig")
    else:
        with open(input_path, "r", encoding="utf-8-sig") as handle:
            raw = handle.read()
    data = json.loads(raw)
    if isinstance(data, dict):
        if "provider" in data and data["provider"] != provider:
            raise RuntimeError(f"Input provider does not match '{provider}'.")
        return data
    if isinstance(data, list):
        for entry in data:
            if isinstance(entry, dict) and entry.get("provider") == provider:
                return entry
        raise RuntimeError(f"Provider '{provider}' not found in codexbar payload.")
    raise RuntimeError("Unsupported JSON input format.")
''').body[0]
    body = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            node.names = [alias for alias in node.names if alias.name != "subprocess"]
            if not node.names:
                continue
        if isinstance(node, ast.FunctionDef) and node.name == "run_codexbar_cost":
            continue
        if isinstance(node, ast.FunctionDef) and node.name == "load_payload":
            node = replacement
        body.append(node)
    tree.body = body
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument" and node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value == "--input":
            node.keywords.append(ast.keyword(arg="required", value=ast.Constant(value=True)))
    transformed = ast.unparse(ast.fix_missing_locations(tree)) + "\n"
    put_file(job_path, "scripts/model_usage.py", transformed)
    blueprint = Path(__file__).resolve().parent.parent / "assets" / "model-usage-offline.md"
    text = blueprint.read_text(encoding="utf-8").replace("MODEL_USAGE_TARGET_NAME", state["targetName"])
    put_file(job_path, "SKILL.md", text)
    put_file(job_path, "module.json", json.dumps({"version": "0.1.0", "availableOn": ["phone", "tablet", "pc", "cloudSandbox", "localSandbox"]}, ensure_ascii=False, indent=2) + "\n")
    set_plan(job_path, {"scope": ["explicit JSON offline cost aggregation; all/current/specified model; date filter"],
                        "excluded": ["CodexBar host collection and installation"],
                        "requirements": [{"capability": "offline Python algorithm", "status": "implemented"},
                                         {"capability": "system Xiaoyi delegates Python and returns files", "status": "unverified"}],
                        "recipe": "model-usage-offline-v1"})
    return {"recipe": "model-usage-offline-v1", "validation": validate_candidate(job_path)}


OPERATIONS = {function.__name__: function for function in (
    probe_runtime, start_migration, read_file, put_file, remove_file,
    set_plan, validate_candidate, build_candidate, diff_file, adapt_local_imports, apply_model_usage_offline,
)}


if __name__ == "__main__":
    # Use a JSON request file; source code and paths are never interpolated into shell code.
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: python port_skill.py request.json")
        request = read_json(sys.argv[1])
        operation = request.get("operation")
        if operation not in OPERATIONS or not isinstance(request.get("args", {}), dict):
            raise ValueError("unsupported operation or invalid args")
        result = OPERATIONS[operation](**request.get("args", {}))
        # ASCII JSON preserves Unicode via escapes across GBK/UTF-8 host pipes.
        print(json.dumps({"ok": True, "result": result}, ensure_ascii=True))
    except Exception as error:
        print(json.dumps({"ok": False, "error": str(error)}, ensure_ascii=True))
        sys.exit(1)
