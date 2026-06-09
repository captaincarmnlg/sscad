from __future__ import annotations

from pathlib import Path
from typing import Optional

from sscad.assemble.assembler import Assembler, assemble_schematic
from sscad.catalog.loader import CatalogRegistry
from sscad.ir.assembly_spec import AssemblySpec, ResolvedAssembly
from sscad.ir.compiler import compile_graph
from sscad.project import default_catalog, load_project
from sscad.schematic.graph import SchematicGraph
from sscad.schematic.parser import parse_schematic


def compile(
    schematic: str | Path,
    project_root: Optional[Path] = None,
    dry_run: bool = False,
) -> ResolvedAssembly:
    """Compile a schematic into a resolved assembly."""
    schematic = Path(schematic)
    root = project_root or load_project(schematic.parent).root
    catalog = CatalogRegistry()
    project = load_project(root)
    for d in project.catalog_dirs:
        if d.exists():
            catalog.load_directory(d)
    graph = parse_schematic(schematic)
    return assemble_schematic(graph, catalog, root, dry_run=dry_run)


def parse(schematic: str | Path) -> SchematicGraph:
    return parse_schematic(schematic)


def to_spec(schematic: str | Path, catalog: Optional[CatalogRegistry] = None) -> AssemblySpec:
    schematic = Path(schematic)
    if catalog is None:
        catalog, _ = default_catalog(schematic.parent)
    graph = parse_schematic(schematic)
    return compile_graph(graph, catalog)


__all__ = [
    "compile",
    "parse",
    "to_spec",
    "Assembler",
    "assemble_schematic",
    "CatalogRegistry",
    "SchematicGraph",
    "AssemblySpec",
    "ResolvedAssembly",
]
