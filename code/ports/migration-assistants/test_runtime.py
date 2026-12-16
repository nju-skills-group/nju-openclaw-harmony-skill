"""Observable whole-package behaviour and archive boundary tests."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZipInfo

sys.path.insert(0, str(Path(__file__).resolve().parent / "runtime/port/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "runtime/diagnose/scripts"))
import port_skill as tool
import analyze_skill as analysis


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source.zip"
        self.files = {
            "original/SKILL.md": b"---\nname: original\ndescription: Source fixture\n---\nUse scripts/main.py\n",
            "original/LICENSE": b"Fixture notice, preserve exactly.\n",
            "original/scripts/main.py": b"from pathlib import Path\nimport unknown_package\ndef calculate(value):\n    return value * 2\n",
            "original/assets/data.bin": bytes(range(256)),
        }
        self.write_archive(self.files)

    def write_archive(self, files):
        with ZipFile(self.source, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)

    def start(self):
        return tool.start_migration(str(self.source), str(self.root / "jobs"), "converted")["job_path"]

    def configure(self, job):
        tool.put_file(job, "SKILL.md", "---\nname: converted\ndescription: Converted fixture\n---\nUse scripts/main.py\n")
        tool.put_file(job, "module.json", '{"version":"0.1.0","availableOn":["phone","cloudSandbox"]}')
        tool.set_plan(job, {"scope": ["double an integer"], "requirements": [], "excluded": []})

    def test_inspects_code_without_importing_unknown_dependency(self):
        report = analysis.inspect_package(str(self.source))
        self.assertEqual(report["python"][0]["functions"], ["calculate"])
        self.assertIn({"module": "unknown_package", "kind": "external-or-unknown"}, report["python"][0]["imports"])

    def test_roundtrip_preserves_binary_resources_and_source(self):
        job = self.start()
        self.configure(job)
        built = tool.build_candidate(job)
        self.assertTrue(built["built"])
        with ZipFile(built["zip_path"]) as archive:
            self.assertEqual(archive.read("converted/assets/data.bin"), bytes(range(256)))
            self.assertEqual(archive.read("converted/LICENSE"), self.files["original/LICENSE"])
        self.assertEqual((Path(job) / "source/SKILL.md").read_bytes(), self.files["original/SKILL.md"])

    def test_records_real_script_modification_and_diff(self):
        job = self.start()
        self.configure(job)
        tool.put_file(job, "scripts/main.py", "def calculate(value):\n    return value * 3\n")
        self.assertIn("value * 3", tool.diff_file(job, "scripts/main.py")["diff"])
        self.assertIn("scripts/main.py", [item["path"] for item in tool.validate_candidate(job)["changes"]])

    def test_build_refuses_python_syntax_error(self):
        job = self.start()
        self.configure(job)
        tool.put_file(job, "scripts/main.py", "def broken(:\n")
        self.assertFalse(tool.build_candidate(job)["built"])

    def test_build_refuses_unimplemented_required_capability(self):
        job = self.start()
        self.configure(job)
        tool.set_plan(job, {"scope": ["query"], "requirements": [{"capability": "real API", "status": "missing"}]})
        self.assertFalse(tool.build_candidate(job)["built"])

    def test_build_refuses_modified_upstream_license(self):
        job = self.start()
        self.configure(job)
        tool.put_file(job, "LICENSE", "Replace source ownership")
        self.assertFalse(tool.build_candidate(job)["built"])

    def test_source_tampering_is_detected(self):
        job = self.start()
        (Path(job) / "source/SKILL.md").write_text("changed", encoding="utf-8")
        with self.assertRaises(ValueError):
            tool.validate_candidate(job)

    def test_prevents_writes_outside_candidate(self):
        job = self.start()
        with self.assertRaises(ValueError):
            tool.put_file(job, "../../escape.py", "pass")
        self.assertFalse((self.root / "escape.py").exists())

    def test_rejects_zip_traversal(self):
        self.write_archive({"../escape.py": b"pass"})
        with self.assertRaises(ValueError):
            analysis.inspect_package(str(self.source))

    def test_rejects_zip_case_collision(self):
        self.write_archive({"a/SKILL.md": b"x", "a/skill.md": b"y"})
        with self.assertRaises(ValueError):
            analysis.inspect_package(str(self.source))

    def test_requires_selection_for_multiple_skills(self):
        self.files["other/SKILL.md"] = b"another"
        self.write_archive(self.files)
        with self.assertRaises(ValueError):
            analysis.inspect_package(str(self.source))
        self.assertEqual(len(analysis.inspect_package(str(self.source), "original/SKILL.md")["files"]), 4)

    def test_companion_service_is_not_silently_published_in_skill_zip(self):
        job = self.start()
        self.configure(job)
        tool.put_file(job, "service/server.py", "print('service')", area="companion")
        built = tool.build_candidate(job)
        with ZipFile(built["zip_path"]) as archive:
            self.assertNotIn("converted/service/server.py", archive.namelist())
        self.assertTrue((Path(job) / "companion/service/server.py").is_file())

    def test_does_not_apply_a_pinned_recipe_to_unrelated_python(self):
        with self.assertRaises((ValueError, FileNotFoundError)):
            tool.apply_model_usage_offline(self.start())

    def test_reports_missing_skill_as_validation_failure(self):
        job = self.start()
        self.configure(job)
        tool.remove_file(job, "SKILL.md", "test missing descriptor")
        self.assertFalse(tool.validate_candidate(job)["passed"])

    def test_preserved_binary_resources_cannot_be_dropped(self):
        job = self.start()
        self.configure(job)
        tool.set_plan(job, {"scope": ["keep resources"], "requirements": [], "preservePaths": ["assets/"]})
        tool.remove_file(job, "assets/data.bin", "controlled missing-resource test")
        self.assertFalse(tool.build_candidate(job)["built"])

    def test_preservation_cannot_silently_point_to_a_nonexistent_path(self):
        job = self.start()
        with self.assertRaises(ValueError):
            tool.set_plan(job, {"scope": ["resources"], "requirements": [], "preservePaths": ["missing/"]})

    def test_local_import_adapter_handles_nested_imports_and_is_idempotent(self):
        job = self.start()
        tool.put_file(job, "scripts/core.py", "VALUE = 1\n")
        tool.put_file(job, "scripts/entry.py", "from core import VALUE\ndef read():\n    from core import VALUE\n    return VALUE\n")
        result = tool.adapt_local_imports(job, ["scripts/entry.py"])
        self.assertEqual(result["changes"][0]["adaptedImports"], 2)
        first = tool.read_file(job, "scripts/entry.py")["content"]
        self.assertIn("    if __package__:", first)
        again = tool.adapt_local_imports(job, ["scripts/entry.py"])
        self.assertEqual(again["changes"][0]["adaptedImports"], 0)
        self.assertEqual(first, tool.read_file(job, "scripts/entry.py")["content"])

    def test_cli_roundtrips_unicode_through_a_gbk_host_pipe(self):
        job = self.start()
        tool.put_file(job, "references/text.txt", "中文输入 ✓ 🧪")
        request = self.root / "unicode-request.json"
        request.write_text(json.dumps({"operation": "read_file", "args": {"job_path": job, "relative_path": "references/text.txt"}}, ensure_ascii=False), encoding="utf-8")
        environment = dict(os.environ, PYTHONIOENCODING="gbk")
        result = subprocess.run([sys.executable, "-B", str(Path(tool.__file__)), str(request)], capture_output=True, env=environment, timeout=10)
        self.assertEqual(result.returncode, 0)
        decoded = json.loads(result.stdout.decode("ascii"))
        self.assertEqual(decoded["result"]["content"], "中文输入 ✓ 🧪")


if __name__ == "__main__":
    unittest.main()
