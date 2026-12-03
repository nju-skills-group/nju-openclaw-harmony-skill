"""Structured entry points for the XiaoYi script runner."""

import re

try:
    from .core import AVAILABLE_STACKS, CSV_CONFIG, search, search_stack
    from .design_system import (
        DesignSystemGenerator, format_ascii_box, format_markdown,
        format_master_md, format_page_override_md,
    )
except ImportError:
    from core import AVAILABLE_STACKS, CSV_CONFIG, search, search_stack
    from design_system import (
        DesignSystemGenerator, format_ascii_box, format_markdown,
        format_master_md, format_page_override_md,
    )


def search_design(query, domain=None, stack=None, max_results=3):
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Provide a design query")
    if domain is not None and domain not in CSV_CONFIG:
        raise ValueError("Unknown domain")
    if stack is not None and stack not in AVAILABLE_STACKS:
        raise ValueError("Unknown stack")
    if stack is not None and domain is not None:
        raise ValueError("Choose either a stack or a domain")
    if type(max_results) is not int or max_results < 1:
        raise ValueError("max_results must be a positive integer")
    if stack is not None:
        return search_stack(query, stack, max_results)
    return search(query, domain, max_results)


def design_system(query, project_name=None, output_format="markdown", page=None, export=False):
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Provide a design query")
    if output_format not in ("markdown", "ascii"):
        raise ValueError("Choose markdown or ascii")
    if type(export) is not bool:
        raise ValueError("export must be a boolean")
    result = DesignSystemGenerator().generate(query, project_name)
    formatter = format_markdown if output_format == "markdown" else format_ascii_box
    files = {}
    if export or page:
        files["design-system/MASTER.md"] = format_master_md(result)
    if page:
        slug = re.sub(r"[^\w-]+", "-", page.strip().lower()).strip("-_")
        if not slug:
            raise ValueError("Provide a valid page name")
        files[f"design-system/pages/{slug}.md"] = format_page_override_md(result, page, query)
    return {"design_system": result, "formatted": formatter(result), "files": files}
