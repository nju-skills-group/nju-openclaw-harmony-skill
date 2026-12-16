"""Generated entry supporting package, script-path and isolated file loading.

Core algorithms and CSV data remain in the original upstream modules.
"""

import hashlib
import importlib
import importlib.util
import re
import sys
from pathlib import Path


def _load_local_modules():
    scripts = Path(__file__).resolve().parent
    namespace = "_uiux_" + hashlib.sha256(str(scripts).encode("utf-8")).hexdigest()[:20]
    if namespace not in sys.modules:
        spec = importlib.util.spec_from_file_location(namespace, scripts / "__init__.py", submodule_search_locations=[str(scripts)])
        package = importlib.util.module_from_spec(spec)
        sys.modules[namespace] = package
        try:
            spec.loader.exec_module(package)
        except Exception:
            sys.modules.pop(namespace, None)
            raise
    return importlib.import_module(namespace + ".core"), importlib.import_module(namespace + ".design_system")


_core, _design = _load_local_modules()


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(label + " must be non-empty text")


def _resources(paths):
    for relative in paths:
        path = _core.DATA_DIR / relative
        if not path.is_file():
            raise FileNotFoundError("Required skill data is missing: " + relative)


def search_design(query, domain=None, stack=None, max_results=3):
    _text(query, "query")
    if domain is not None and (not isinstance(domain, str) or domain not in _core.CSV_CONFIG):
        raise ValueError("unknown domain")
    if stack is not None and (not isinstance(stack, str) or stack not in _core.AVAILABLE_STACKS):
        raise ValueError("unknown stack")
    if domain is not None and stack is not None:
        raise ValueError("choose domain or stack")
    if type(max_results) is not int or max_results < 1:
        raise ValueError("max_results must be a positive integer")
    if stack is not None:
        _resources([_core.STACK_CONFIG[stack]["file"]])
        return _core.search_stack(query, stack, max_results)
    actual_domain = domain if domain is not None else _core.detect_domain(query)
    _resources([_core.CSV_CONFIG[actual_domain]["file"]])
    return _core.search(query, domain, max_results)


def design_system(query, project_name=None, output_format="markdown", page=None, export=False):
    _text(query, "query")
    if project_name is not None:
        _text(project_name, "project_name")
    if output_format not in ("markdown", "ascii"):
        raise ValueError("unknown output format")
    if type(export) is not bool:
        raise ValueError("export must be boolean")
    slug = None
    if page is not None:
        _text(page, "page")
        slug = re.sub(r"[^\w-]+", "-", page.strip().lower()).strip("-_")
        if not slug:
            raise ValueError("page must have a usable name")
    domains = set(_design.SEARCH_CONFIG) | ({"ux"} if page is not None else set())
    _resources([_design.REASONING_FILE] + [_core.CSV_CONFIG[name]["file"] for name in sorted(domains)])
    result = _design.DesignSystemGenerator().generate(query, project_name)
    files = {}
    if export or page is not None:
        files["design-system/MASTER.md"] = _design.format_master_md(result)
    if page is not None:
        files[f"design-system/pages/{slug}.md"] = _design.format_page_override_md(result, page, query)
    formatted = _design.format_markdown(result) if output_format == "markdown" else _design.format_ascii_box(result)
    return {"design_system": result, "formatted": formatted, "files": files}
