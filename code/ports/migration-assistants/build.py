"""Validate and deterministically package this project's tool-assisted Skills.

This deliberately narrow profile is not Huawei's official validator and does
not test model behaviour, device routing, tool availability or publication.
Build dependency: PyYAML (available in the bundled authoring runtime).
"""

import ast
import hashlib
import io
import json
import re
import shutil
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import yaml

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
NAMES = ("skill-migration-diagnose", "xiaoyi-skill-adapter")
PROFILES = {
    "skill-migration-diagnose": {
        "role": "read-only-diagnosis",
        "sourceRoot": "runtime/diagnose",
        "entrypoint": "scripts/analyze_skill.py",
        "resources": {"scripts/analyze_skill.py"},
        "operations": {"probe_runtime", "inspect_package"},
    },
    "xiaoyi-skill-adapter": {
        "role": "migration-and-packaging",
        "sourceRoot": "runtime/port",
        "entrypoint": "scripts/port_skill.py",
        "resources": {"scripts/port_skill.py", "assets/model-usage-offline.md", "references/porting-recipes.md"},
        "operations": {"probe_runtime", "start_migration", "read_file", "put_file", "remove_file", "set_plan", "validate_candidate", "build_candidate", "diff_file", "adapt_local_imports", "apply_model_usage_offline"},
    },
}


def files_for(name):
    return {"SKILL.md", "module.json", "LICENSE"} | PROFILES[name]["resources"]
NAME_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
VERSION_RE = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z")


class UniqueLoader(yaml.SafeLoader):
    """Reject ambiguous duplicate keys instead of silently taking the last."""


def unique_mapping(loader, node):
    pairs = loader.construct_pairs(node)
    result = {}
    for key, value in pairs:
        if not isinstance(key, str) or key in result:
            raise ValueError("frontmatter keys must be unique strings")
        result[key] = value
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: " + key)
        result[key] = value
    return result


def validate(folder):
    folder = Path(folder)
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError("expected a real Skill directory")
    if folder.name not in PROFILES:
        raise ValueError("unknown project Skill profile")
    profile = PROFILES[folder.name]
    files = files_for(folder.name)
    children = list(folder.rglob("*"))
    if any(item.is_symlink() for item in children):
        raise ValueError("runtime paths must not be symlinks")
    if {item.relative_to(folder).as_posix() for item in children if item.is_file()} != files:
        raise ValueError("runtime file set differs from the project's declared helper resources")
    directories = {str(parent) for name in files for parent in PurePosixPath(name).parents if str(parent) != "."}
    if {item.relative_to(folder).as_posix() for item in children if item.is_dir()} != directories:
        raise ValueError("unexpected runtime directory")
    tree = ast.parse((folder / profile["entrypoint"]).read_text(encoding="utf-8"))
    functions = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
    if not profile["operations"] <= functions:
        raise ValueError("declared role operation has no implementation")
    if folder.name == "skill-migration-diagnose" and functions & (PROFILES["xiaoyi-skill-adapter"]["operations"] - {"probe_runtime"}):
        raise ValueError("diagnosis package contains migration operations")
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    match = re.fullmatch(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not match:
        raise ValueError("invalid YAML frontmatter framing")
    metadata = yaml.load(match[1], Loader=UniqueLoader)
    if not isinstance(metadata, dict) or set(metadata) != {"name", "description", "license"}:
        raise ValueError("unexpected or missing frontmatter fields for this profile")
    name = metadata["name"]
    if not isinstance(name, str) or len(name) > 64 or not NAME_RE.fullmatch(name) or name != folder.name:
        raise ValueError("invalid Skill name or directory/name mismatch")
    description = metadata["description"]
    if not isinstance(description, str) or not description.strip():
        raise ValueError("description must be non-empty text")
    limit = 512 if any(ord(char) > 127 for char in description) else 1024
    if len(description) > limit:
        raise ValueError("description exceeds conservative character budget")
    body = match[2]
    if not body.strip() or len(body.splitlines()) > 500:
        raise ValueError("body exceeds this project's 500-line budget or is empty")
    if metadata["license"] != "MIT":
        raise ValueError("these original project Skills use the repository MIT license")
    if (folder / "LICENSE").read_bytes() != (REPO / "LICENSE").read_bytes():
        raise ValueError("license notice differs from repository license")
    module = json.loads((folder / "module.json").read_text(encoding="utf-8"), object_pairs_hook=json_object)
    if not isinstance(module, dict) or set(module) != {"version", "availableOn"}:
        raise ValueError("unexpected module fields for the private-script profile")
    if not isinstance(module["version"], str) or not VERSION_RE.fullmatch(module["version"]):
        raise ValueError("expected a stable major.minor.patch version")
    devices = module["availableOn"]
    if not isinstance(devices, list) or not devices or any(not isinstance(item, str) for item in devices):
        raise ValueError("availableOn must be a non-empty list of strings")
    if len(devices) != len(set(devices)) or not set(devices) <= {"phone", "tablet", "pc", "cloudSandbox", "localSandbox"} or not set(devices) & {"phone", "tablet", "pc"}:
        raise ValueError("declare a system device entry and only the project's supported execution locations")
    return {
        "name": name,
        "role": profile["role"],
        "entrypoint": profile["entrypoint"],
        "operations": sorted(profile["operations"]),
        "version": module["version"],
        "descriptionCharacters": len(description),
        "bodyLines": len(body.splitlines()),
        "declaredDevices": devices,
    }


def zip_bytes(folder):
    folder = Path(folder)
    validate(folder)
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(files_for(folder.name)):
            info = ZipInfo(f"{folder.name}/{name}", date_time=(2026, 12, 11, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, (folder / name).read_bytes(), compresslevel=9)
    return buffer.getvalue()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sync_runtime():
    for name in NAMES:
        destination = ROOT / "platform" / name
        # Remove only the three explicitly superseded files from our old packages.
        for obsolete in ("scripts/migration_tools.py", "scripts/model-usage-offline.md", "scripts/migration-recipes.md"):
            path = destination / obsolete
            if path.is_symlink() or destination.resolve() not in path.resolve().parents:
                raise ValueError("unexpected obsolete runtime path")
            if path.is_file():
                path.unlink()
        profile = PROFILES[name]
        for filename in profile["resources"]:
            target = destination / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / profile["sourceRoot"] / filename, target)


def main():
    sync_runtime()
    output = REPO / "output" / "migration-assistants"
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for name in NAMES:
        folder = ROOT / "platform" / name
        files = files_for(name)
        record = validate(folder)
        payload = zip_bytes(folder)
        if payload != zip_bytes(folder):
            raise ValueError("non-deterministic package")
        with ZipFile(io.BytesIO(payload)) as archive:
            if archive.testzip() is not None:
                raise ValueError("ZIP CRC failure")
            if set(archive.namelist()) != {f"{name}/{file}" for file in files}:
                raise ValueError("incorrect ZIP layout")
            for file in files:
                if archive.read(f"{name}/{file}") != (folder / file).read_bytes():
                    raise ValueError("archive/source byte mismatch")
        filename = f"{name}-{record['version']}.zip"
        (output / filename).write_bytes(payload)
        record.update({
            "zip": filename,
            "zipSha256": sha(payload),
            "files": {file: sha((folder / file).read_bytes()) for file in sorted(files)},
            "localProfileCheck": "passed",
            "officialPlatformValidation": "not-run",
            "modelBehaviourTests": "not-run",
            "systemXiaoyiDeviceTests": "not-run",
            "marketPublication": "not-submitted",
        })
        results.append(record)
    manifest = {"schemaVersion": "3.0", "profile": "project-role-separated-v3", "skills": results}
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
