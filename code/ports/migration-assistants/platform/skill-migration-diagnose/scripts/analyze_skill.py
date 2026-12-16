"""Read-only source Skill inspection. Does not extract, modify or execute input."""
import ast
import hashlib
import json
import re
import stat
import sys
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

MAX_FILES = 2000
MAX_TOTAL = 50 * 1024 * 1024
MAX_FILE = 8 * 1024 * 1024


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


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field: " + key)
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object)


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


def inspect_package(archive_path, skill_path=None):
    files = choose_source(archive_files(archive_path), skill_path)
    report = inventory(files)
    report["sourceZipSha256"] = digest(Path(archive_path).read_bytes())
    return report

OPERATIONS = {"probe_runtime": probe_runtime, "inspect_package": inspect_package}

if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: python analyze_skill.py request.json")
        request = read_json(sys.argv[1])
        operation = request.get("operation")
        if operation not in OPERATIONS or not isinstance(request.get("args", {}), dict):
            raise ValueError("unsupported read-only operation or invalid args")
        result = OPERATIONS[operation](**request.get("args", {}))
        print(json.dumps({"ok": True, "result": result}, ensure_ascii=True))
    except Exception as error:
        print(json.dumps({"ok": False, "error": str(error)}, ensure_ascii=True))
        sys.exit(1)
