from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

@dataclass
class ProjectConfig:
    root: Path
    schematic: Path
    catalog_dirs: List[Path] = field(default_factory=list)
    parts_dir: Path = field(default_factory=Path)
    models_dir: Path = field(default_factory=Path)
    build_dir: Path = field(default_factory=Path)
    schema_version: int = 1


def _parse_sscad_toml(path: Path) -> dict:
    section = None
    result: dict = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            continue
        if "=" in line:
            key, _, val = line.partition("=")
            key, val = key.strip(), val.strip().strip('"')
            if section == "sscad":
                if val.startswith("[") and val.endswith("]"):
                    result[key] = [v.strip().strip('"') for v in val[1:-1].split(",") if v.strip()]
                else:
                    result[key] = val
    return result


def find_project_root(start: Optional[Path] = None) -> Path:
    start = start or Path.cwd()
    for parent in [start, *start.parents]:
        if (parent / "sscad.toml").exists():
            return parent
    return start


def load_project(root: Optional[Path] = None) -> ProjectConfig:
    root = root or find_project_root()
    toml_path = root / "sscad.toml"
    defaults = {
        "schematic": "schematic.puml",
        "catalog": ["catalog"],
        "parts": "parts",
        "models": "models",
        "build": "build",
        "schema_version": 1,
    }
    if toml_path.exists():
        cfg = {**defaults, **_parse_sscad_toml(toml_path)}
    else:
        cfg = defaults
    catalog = cfg.get("catalog", ["catalog"])
    if isinstance(catalog, str):
        catalog = [catalog]
    return ProjectConfig(
        root=root,
        schematic=root / cfg["schematic"],
        catalog_dirs=[root / c for c in catalog],
        parts_dir=root / cfg["parts"],
        models_dir=root / cfg["models"],
        build_dir=root / cfg["build"],
        schema_version=int(cfg.get("schema_version", 1)),
    )


def default_catalog(start: Optional[Path] = None):
    from sscad.catalog.loader import CatalogRegistry

    root = find_project_root(start) if start else find_project_root()
    project = load_project(root)
    registry = CatalogRegistry()
    for cat_dir in project.catalog_dirs:
        if cat_dir.exists():
            registry.load_directory(cat_dir)
    return registry, project
