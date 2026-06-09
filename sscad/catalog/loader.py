from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


@dataclass
class CatalogType:
    name: str
    abstract: bool = False
    extends: Optional[str] = None
    builder: Optional[str] = None
    ports: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    snap: Dict[str, Any] = field(default_factory=dict)
    mate: Dict[str, Any] = field(default_factory=dict)
    erc: Dict[str, Any] = field(default_factory=dict)
    pipe: Dict[str, Any] = field(default_factory=dict)
    sim: Dict[str, Any] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict)


class CatalogRegistry:
    def __init__(self):
        self._types: Dict[str, CatalogType] = {}
        self._resolved: Dict[str, CatalogType] = {}

    def load_directory(self, path: str | Path):
        path = Path(path)
        for yaml_file in sorted(path.glob("*.yaml")):
            self.load_file(yaml_file)

    def load_file(self, path: Path):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not data:
            return
        if "types" in data:
            for name, spec in data["types"].items():
                self._register_type(name, spec)
        elif "type" in data:
            self._register_type(data["type"], data)

    def _register_type(self, name: str, spec: Dict[str, Any]):
        ct = CatalogType(
            name=name,
            abstract=spec.get("abstract", False),
            extends=spec.get("extends"),
            builder=spec.get("builder"),
            ports=copy.deepcopy(spec.get("ports", {})),
            snap=copy.deepcopy(spec.get("snap", {})),
            mate=copy.deepcopy(spec.get("mate", {})),
            erc=copy.deepcopy(spec.get("erc", {})),
            pipe=copy.deepcopy(spec.get("pipe", {})),
            sim=copy.deepcopy(spec.get("sim", {})),
            raw=copy.deepcopy(spec),
        )
        self._types[name] = ct
        self._resolved.pop(name, None)

    def has_type(self, name: str) -> bool:
        return name in self._types

    def resolve(self, name: str) -> CatalogType:
        if name in self._resolved:
            return self._resolved[name]
        if name not in self._types:
            raise KeyError(f"Unknown catalog type: {name}")
        base = copy.deepcopy(self._types[name])
        if base.extends:
            parent = self.resolve(base.extends)
            base = self._merge_types(parent, base)
        self._resolve_port_inheritance(base)
        self._resolved[name] = base
        return base

    def _merge_types(self, parent: CatalogType, child: CatalogType) -> CatalogType:
        merged = CatalogType(name=child.name, raw=child.raw)
        merged.abstract = child.abstract
        merged.extends = child.extends
        merged.builder = child.builder or parent.builder
        merged.ports = copy.deepcopy(parent.ports)
        merged.ports.update(child.ports)
        merged.snap = {**parent.snap, **child.snap}
        merged.mate = {**parent.mate, **child.mate}
        merged.erc = {**parent.erc, **child.erc}
        merged.pipe = {**parent.pipe, **child.pipe}
        merged.sim = {**parent.sim, **child.sim}
        return merged

    def _resolve_port_inheritance(self, ct: CatalogType):
        resolved_ports: Dict[str, Dict[str, Any]] = {}
        for pname, pspec in ct.ports.items():
            if "inherits" in pspec:
                parent_name = pspec["inherits"]
                parent_port = ct.ports.get(parent_name, {})
                merged = copy.deepcopy(parent_port)
                merged.update({k: v for k, v in pspec.items() if k != "inherits"})
                resolved_ports[pname] = merged
            else:
                resolved_ports[pname] = pspec
        ct.ports = resolved_ports

    def port_names(self, type_name: str) -> List[str]:
        return list(self.resolve(type_name).ports.keys())

    def get_behavior(self, type_name: str) -> str:
        snap = self.resolve(type_name).snap
        return snap.get("behavior", "connects")

    def get_snap_codes(self, type_name: str) -> List[str]:
        snap = self.resolve(type_name).snap
        codes = snap.get("default_codes", [])
        return list(codes) if isinstance(codes, list) else [codes]
