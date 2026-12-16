"""Checks for packaging mistakes that can invalidate a platform submission."""

import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from build import NAMES, ROOT, files_for, validate, zip_bytes


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name) / NAMES[0]
        shutil.copytree(ROOT / "platform" / NAMES[0], self.folder)

    def mutate_module(self, **updates):
        path = self.folder / "module.json"
        module = json.loads(path.read_text(encoding="utf-8"))
        module.update(updates)
        path.write_text(json.dumps(module), encoding="utf-8")

    def test_both_real_packages_validate(self):
        for name in NAMES:
            with self.subTest(name=name):
                self.assertEqual(validate(ROOT / "platform" / name)["name"], name)

    def test_zip_rebuild_is_identical_and_round_trips(self):
        for name in NAMES:
            folder = ROOT / "platform" / name
            files = files_for(name)
            first = zip_bytes(folder)
            self.assertEqual(first, zip_bytes(folder))
            with ZipFile(io.BytesIO(first)) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(set(archive.namelist()), {f"{name}/{item}" for item in files})
                for item in files:
                    self.assertEqual(archive.read(f"{name}/{item}"), (folder / item).read_bytes())

    def test_rejects_missing_module(self):
        (self.folder / "module.json").unlink()
        with self.assertRaises(ValueError):
            validate(self.folder)

    def test_rejects_accidental_test_or_secret_file(self):
        (self.folder / "test-account.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(ValueError):
            validate(self.folder)

    def test_rejects_name_mismatch(self):
        path = self.folder / "SKILL.md"
        path.write_text(path.read_text(encoding="utf-8").replace("name: " + NAMES[0], "name: other-name", 1), encoding="utf-8")
        with self.assertRaises(ValueError):
            validate(self.folder)

    def test_rejects_duplicate_yaml_field(self):
        path = self.folder / "SKILL.md"
        path.write_text(path.read_text(encoding="utf-8").replace("license: MIT", "license: MIT\nlicense: MIT", 1), encoding="utf-8")
        with self.assertRaises(ValueError):
            validate(self.folder)

    def test_rejects_duplicate_json_field(self):
        (self.folder / "module.json").write_text('{"version":"0.1.0","version":"0.2.0","availableOn":["phone"]}', encoding="utf-8")
        with self.assertRaises(ValueError):
            validate(self.folder)

    def test_rejects_invalid_version(self):
        self.mutate_module(version="01.0.0")
        with self.assertRaises(ValueError):
            validate(self.folder)

    def test_rejects_wrong_execution_location(self):
        self.mutate_module(availableOn=["cloudSandbox"])
        with self.assertRaises(ValueError):
            validate(self.folder)

    def test_rejects_unprovided_business_tool(self):
        self.mutate_module(toolDependencies=["imaginary_converter"])
        with self.assertRaises(ValueError):
            validate(self.folder)

    def test_rejects_oversized_description(self):
        path = self.folder / "SKILL.md"
        text = path.read_text(encoding="utf-8")
        start = text.index("description: ")
        end = text.index("\n", start)
        path.write_text(text[:start] + "description: " + "字" * 513 + text[end:], encoding="utf-8")
        with self.assertRaises(ValueError):
            validate(self.folder)

    def test_rejects_missing_license(self):
        (self.folder / "LICENSE").write_text("", encoding="utf-8")
        with self.assertRaises(ValueError):
            validate(self.folder)


if __name__ == "__main__":
    unittest.main()
