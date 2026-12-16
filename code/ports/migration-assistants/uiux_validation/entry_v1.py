"""First generated entry: source functions exposed as structured calls."""

import re

try:
    from .core import AVAILABLE_STACKS, CSV_CONFIG, search, search_stack
    from .design_system import DesignSystemGenerator, format_ascii_box, format_markdown, format_master_md, format_page_override_md
except ImportError:
    from core import AVAILABLE_STACKS, CSV_CONFIG, search, search_stack
    from design_system import DesignSystemGenerator, format_ascii_box, format_markdown, format_master_md, format_page_override_md


def search_design(query, domain=None, stack=None, max_results=3):
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be non-empty text")
    if domain is not None and domain not in CSV_CONFIG:
        raise ValueError("unknown domain")
    if stack is not None and stack not in AVAILABLE_STACKS:
        raise ValueError("unknown stack")
    if domain is not None and stack is not None:
        raise ValueError("choose domain or stack")
    if type(max_results) is not int or max_results < 1:
        raise ValueError("max_results must be a positive integer")
    return search_stack(query, stack, max_results) if stack is not None else search(query, domain, max_results)


def design_system(query, project_name=None, output_format="markdown", page=None, export=False):
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be non-empty text")
    if output_format not in ("markdown", "ascii"):
        raise ValueError("unknown output format")
    if type(export) is not bool:
        raise ValueError("export must be boolean")
    result = DesignSystemGenerator().generate(query, project_name)
    files = {}
    if export or page:
        files["design-system/MASTER.md"] = format_master_md(result)
    if page:
        slug = re.sub(r"[^\w-]+", "-", page.strip().lower()).strip("-_")
        if not slug:
            raise ValueError("page must have a usable name")
        files[f"design-system/pages/{slug}.md"] = format_page_override_md(result, page, query)
    formatted = format_markdown(result) if output_format == "markdown" else format_ascii_box(result)
    return {"design_system": result, "formatted": formatted, "files": files}
