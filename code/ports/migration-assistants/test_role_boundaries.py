"""Check actual packaged role capabilities and read-only behaviour."""

import ast
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from build import NAMES, PROFILES, ROOT, zip_bytes


class RoleBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.packages = self.root / "packages"
        self.entries = {}
        for name in NAMES:
            with ZipFile(io.BytesIO(zip_bytes(ROOT / "platform" / name))) as archive:
                archive.extractall(self.packages)
            self.entries[name] = self.packages / name / PROFILES[name]["entrypoint"]
        self.source = self.root / "source.zip"
        marker = self.root / "source-code-executed.txt"
        script = f"from pathlib import Path\nPath({str(marker)!r}).write_text('executed')\n"
        with ZipFile(self.source, "w") as archive:
            archive.writestr("input/SKILL.md", "---\nname: input\ndescription: Test fixture\n---\nProcess local data\n")
            archive.writestr("input/scripts/source.py", script)
            archive.writestr("input/assets/data.bin", bytes(range(32)))
        self.number = 0

    def snapshot(self):
        return {path.relative_to(self.root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in self.root.rglob("*") if path.is_file()}

    def request(self, name, operation, arguments):
        self.number += 1
        request = self.root / f"request-{self.number}.json"
        request.write_text(json.dumps({"operation": operation, "args": arguments}), encoding="utf-8")
        return request

    def run_request(self, name, request):
        process = subprocess.run([sys.executable, "-B", str(self.entries[name]), str(request)],
                                 cwd=str(self.packages / name), capture_output=True, timeout=10)
        return process.returncode, json.loads(process.stdout.decode("ascii"))

    def call(self, name, operation, **args):
        code, result = self.run_request(name, self.request(name, operation, args))
        self.assertEqual(code, 0, result)
        self.assertTrue(result["ok"], result)
        return result["result"]

    def test_readonly_inspection_does_not_extract_or_execute_source(self):
        name = NAMES[0]
        request = self.request(name, "inspect_package", {"archive_path": str(self.source)})
        before = self.snapshot()
        code, result = self.run_request(name, request)
        self.assertEqual(code, 0)
        self.assertEqual(len(result["result"]["files"]), 3)
        self.assertEqual(before, self.snapshot())
        self.assertFalse((self.root / "source-code-executed.txt").exists())

    def test_diagnosis_rejects_mutating_operations_without_side_effects(self):
        sentinel = self.root / "keep.txt"
        sentinel.write_text("original", encoding="utf-8")
        for operation in ("start_migration", "put_file", "remove_file", "set_plan", "build_candidate", "adapt_local_imports", "apply_model_usage_offline"):
            with self.subTest(operation=operation):
                request = self.request(NAMES[0], operation, {"archive_path": str(self.source), "workspace_path": str(self.root / "unexpected-job"),
                    "target_name": "test", "job_path": str(self.root), "relative_path": "keep.txt", "content": "modified", "reason": "test"})
                before = self.snapshot()
                code, result = self.run_request(NAMES[0], request)
                self.assertNotEqual(code, 0)
                self.assertFalse(result["ok"])
                self.assertEqual(before, self.snapshot())

    def test_diagnostic_module_does_not_contain_hidden_migration_functions(self):
        path = self.entries[NAMES[0]]
        spec = importlib.util.spec_from_file_location("packaged_readonly_analysis", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(set(module.OPERATIONS), {"probe_runtime", "inspect_package"})
        for operation in PROFILES[NAMES[1]]["operations"] - {"probe_runtime"}:
            self.assertFalse(hasattr(module, operation), operation)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        forbidden = {"write_text", "write_bytes", "unlink", "mkdir", "rename", "rmdir", "extract", "extractall", "writestr"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                self.assertNotIn(node.func.attr, forbidden)

    def test_diagnostic_zip_has_no_migration_code_or_recipe_resources(self):
        with ZipFile(io.BytesIO(zip_bytes(ROOT / "platform" / NAMES[0]))) as archive:
            self.assertEqual(set(archive.namelist()), {
                f"{NAMES[0]}/SKILL.md", f"{NAMES[0]}/module.json", f"{NAMES[0]}/LICENSE", f"{NAMES[0]}/scripts/analyze_skill.py"})

    def test_porting_package_can_build_without_importing_diagnostic_package(self):
        name = NAMES[1]
        job = self.call(name, "start_migration", archive_path=str(self.source), workspace_path=str(self.root / "jobs"), target_name="converted")["job_path"]
        self.call(name, "put_file", job_path=job, relative_path="SKILL.md", content="---\nname: converted\ndescription: Converted fixture\n---\nUse data\n")
        self.call(name, "put_file", job_path=job, relative_path="module.json", content='{"version":"0.1.0","availableOn":["phone"]}')
        self.call(name, "set_plan", job_path=job, plan={"scope": ["fixture"], "requirements": []})
        result = self.call(name, "build_candidate", job_path=job)
        self.assertTrue(result["built"])
        with ZipFile(result["zip_path"]) as archive:
            self.assertEqual(archive.read("converted/assets/data.bin"), bytes(range(32)))
        self.assertFalse((self.root / "source-code-executed.txt").exists())
        code, response = self.run_request(name, self.request(name, "inspect_package", {"archive_path": str(self.source)}))
        self.assertNotEqual(code, 0)
        self.assertFalse(response["ok"])


if __name__ == "__main__":
    unittest.main()
