from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Type

from sscad.catalog.loader import CatalogRegistry
from sscad.core.model_data import (
    Axis,
    Node,
    NodeBehavior,
    NodeSource,
    Part,
    SnapType,
    Vector,
)


class NodeDef:
    def __init__(
        self,
        name: str,
        position_fn: Callable[[], tuple],
        snap_codes: Optional[List[str]] = None,
        behavior: str = "connects",
        axis: Optional[Vector] = None,
    ):
        self.name = name
        self.position_fn = position_fn
        self.snap_codes = snap_codes or []
        self.behavior = behavior
        self.axis = axis or Vector(0, 0, 1)

    def to_node(self) -> Node:
        pos = self.position_fn()
        if hasattr(pos, "val"):
            # CadQuery Vector
            position = Vector(pos.x, pos.y, pos.z)
        elif isinstance(pos, (tuple, list)):
            position = Vector(pos[0], pos[1], pos[2])
        else:
            position = Vector(0, 0, 0)
        behavior = NodeBehavior(self.behavior) if self.behavior in NodeBehavior._value2member_map_ else NodeBehavior.CONNECTS
        return Node(
            name=self.name,
            position=position,
            z_axis=Axis(self.axis.normalize(), "z"),
            behavior=behavior,
            snap_codes=list(self.snap_codes),
            snap_type=SnapType.FIXED,
            source=NodeSource.CADQUERY,
        )


def node(
    name: str,
    snap_code: Optional[str] = None,
    behavior: str = "connects",
    axis: Optional[Vector] = None,
):
    def decorator(fn: Callable):
        codes = [snap_code] if snap_code else []
        nd = NodeDef(name, fn, snap_codes=codes, behavior=behavior, axis=axis)

        def wrapper():
            return nd.to_node()

        wrapper._sscad_node_def = nd  # type: ignore
        wrapper.__name__ = fn.__name__
        return wrapper

    return decorator


class PartBuilder:
    catalog_type: str = ""

    def __init__(self, catalog: Optional[CatalogRegistry] = None):
        self.catalog = catalog

    def build(self, params: Optional[Dict[str, Any]] = None) -> Part:
        raise NotImplementedError

    def _apply_catalog_defaults(self, part: Part):
        if not self.catalog or not self.catalog_type:
            return
        ct = self.catalog.resolve(self.catalog_type)
        part.catalog_type = self.catalog_type
        for port_name, pspec in ct.ports.items():
            if port_name in part.exposed_nodes and port_name not in part.nodes:
                axis_vals = pspec.get("axis", [0, 0, 1])
                behavior = pspec.get("behavior", ct.snap.get("behavior", "connects"))
                codes = []
                if "snap_code" in pspec:
                    codes.append(pspec["snap_code"])
                codes.extend(ct.snap.get("default_codes", []))
                part.add_node(
                    Node(
                        name=port_name,
                        position=Vector(0, 0, 0),
                        z_axis=Axis(Vector(*axis_vals).normalize(), "z"),
                        behavior=NodeBehavior(behavior) if behavior in NodeBehavior._value2member_map_ else NodeBehavior.CONNECTS,
                        snap_codes=codes,
                        source=NodeSource.CATALOG,
                    )
                )


def load_builder_module(builder_path: str, project_root: Path) -> Type[PartBuilder]:
    full = project_root / builder_path
    spec = importlib.util.spec_from_file_location(full.stem, full)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load builder: {builder_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for attr in dir(mod):
        obj = getattr(mod, attr)
        if isinstance(obj, type) and issubclass(obj, PartBuilder) and obj is not PartBuilder:
            return obj
    raise ImportError(f"No PartBuilder subclass in {builder_path}")
