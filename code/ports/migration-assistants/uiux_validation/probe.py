"""Isolated process worker used for real package/function behaviour checks."""

import hashlib
import importlib
import importlib.util
import json
import re
import sys
from datetime import datetime
from pathlib import Path


class FrozenDateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 11, 12, 0, 0, tzinfo=tz)


def main(request):
    scripts = Path(request["root"]).resolve() / "scripts"
    mode = request.get("mode", "package")
    if mode in {"source", "scriptpath"}:
        sys.path.insert(0, str(scripts))
        if mode == "source":
            core = importlib.import_module("core")
            design = importlib.import_module("design_system")
            module = None
        else:
            module = importlib.import_module("xiaoyi")
    elif mode == "file":
        spec = importlib.util.spec_from_file_location("isolated_entry", scripts / "xiaoyi.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    else:
        namespace = "fixture_" + hashlib.sha256(str(scripts).encode()).hexdigest()[:16]
        spec = importlib.util.spec_from_file_location(namespace, scripts / "__init__.py", submodule_search_locations=[str(scripts)])
        package = importlib.util.module_from_spec(spec)
        sys.modules[namespace] = package
        spec.loader.exec_module(package)
        module = importlib.import_module(namespace + ".xiaoyi")
    # The export timestamp is deliberately controlled, not dropped from results.
    for name, loaded in list(sys.modules.items()):
        if name == "design_system" or name.endswith(".design_system"):
            loaded.datetime = FrozenDateTime
    args = request.get("args", {})
    operation = request["function"]
    if module is not None:
        return getattr(module, operation)(**args)
    if operation == "search_design":
        if args.get("stack"):
            return core.search_stack(args["query"], args["stack"], args.get("max_results", 3))
        return core.search(args["query"], args.get("domain"), args.get("max_results", 3))
    result = design.DesignSystemGenerator().generate(args["query"], args.get("project_name"))
    formatted = design.format_ascii_box(result) if args.get("output_format") == "ascii" else design.format_markdown(result)
    files = {}
    if args.get("export") or args.get("page"):
        files["design-system/MASTER.md"] = design.format_master_md(result)
    if args.get("page"):
        page = args["page"]
        slug = re.sub(r"[^\w-]+", "-", page.strip().lower()).strip("-_")
        files[f"design-system/pages/{slug}.md"] = design.format_page_override_md(result, page, args["query"])
    return {"design_system": result, "formatted": formatted, "files": files}


if __name__ == "__main__":
    try:
        result = main(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
        print(json.dumps({"ok": True, "result": result}, ensure_ascii=True, sort_keys=True))
    except Exception as error:
        print(json.dumps({"ok": False, "errorType": type(error).__name__, "error": str(error)}, ensure_ascii=True))
        sys.exit(1)
