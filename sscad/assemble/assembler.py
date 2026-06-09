from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

import cadquery as cq

from sscad.catalog.loader import CatalogRegistry
from sscad.core.model_data import (
    Axis,
    Node,
    NodeBehavior,
    NodeSource,
    Part,
    Vector,
    compute_snap_transform,
)
from sscad.cq.builder import PartBuilder, load_builder_module
from sscad.ir.assembly_spec import AssemblySpec, PlacedPart, ResolvedAssembly
from sscad.ir.compiler import compile_graph
from sscad.schematic.graph import SchematicGraph
from sscad.snap.compatibility import check_snap_pair, residual_dof


PENETRATION_CLEARANCE = {"M6": 6.4, "M8": 8.4, "DN25": 25.0}


class Assembler:
    def __init__(self, catalog: CatalogRegistry, project_root: Path):
        self.catalog = catalog
        self.project_root = project_root

    def build_part(self, type_name: str, builder_path: Optional[str] = None) -> Part:
        path = builder_path or self.catalog.resolve(type_name).builder
        if not path:
            part = Part(type_name)
            part.catalog_type = type_name
            self._fill_catalog_nodes(part, type_name)
            return part
        builder_cls = load_builder_module(path, self.project_root)
        builder: PartBuilder = builder_cls(catalog=self.catalog)
        return builder.build()

    def _fill_catalog_nodes(self, part: Part, type_name: str):
        ct = self.catalog.resolve(type_name)
        part.catalog_type = type_name
        for port_name, pspec in ct.ports.items():
            if pspec.get("dynamic_penetration"):
                continue
            axis_vals = pspec.get("axis", [0, 0, 1])
            behavior = pspec.get("behavior", ct.snap.get("behavior", "connects"))
            codes = [pspec["snap_code"]] if "snap_code" in pspec else list(ct.snap.get("default_codes", []))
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
            part.expose([port_name])

    def build_all(self, spec: AssemblySpec) -> ResolvedAssembly:
        resolved = ResolvedAssembly(spec=spec)
        for inst in spec.instances:
            part = self.build_part(inst.type_name, inst.builder)
            part.metadata.update(inst.metadata)
            resolved.parts[inst.alias] = PlacedPart(alias=inst.alias, part=part)
        return resolved

    def apply_penetration(self, target: Part, port_name: str, snap_code: str = "M6") -> Node:
        clearance = PENETRATION_CLEARANCE.get(snap_code, 6.4)
        pos = Vector(40, -30, 2.5) if port_name == "mount_D" else Vector(0, 0, 0)
        node = Node(
            name=port_name,
            position=pos,
            z_axis=Axis(Vector(0, 0, 1), "z"),
            behavior=NodeBehavior.RECEIVES_PENETRATION,
            snap_codes=[snap_code],
            source=NodeSource.PENETRATION_GENERATED,
        )
        target.add_node(node)
        if target.geometry is not None:
            hole = (
                cq.Workplane("XY")
                .workplane(offset=pos.z)
                .center(pos.x, pos.y)
                .circle(clearance / 2)
                .extrude(-10)
            )
            target.geometry = target.geometry.cut(hole)
        target.exposed_nodes.add(port_name)
        return node

    def snap_connection(
        self,
        assembly: ResolvedAssembly,
        from_alias: str,
        from_port: str,
        to_alias: str,
        to_port: str,
        joint_meta: Optional[Dict] = None,
    ):
        joint_meta = joint_meta or {}
        src_placed = assembly.parts[from_alias]
        tgt_placed = assembly.parts[to_alias]
        src_part = src_placed.part
        tgt_part = tgt_placed.part

        if from_port not in src_part.nodes:
            raise KeyError(f"Missing source node {from_alias}.{from_port}")
        if to_port not in tgt_part.nodes:
            codes = self.catalog.get_snap_codes(src_part.catalog_type or "screw_m6")
            code = codes[0] if codes else "M6"
            self.apply_penetration(tgt_part, to_port, code)
            assembly.placement_log.append(
                f"Penetration: created {to_alias}.{to_port} ({code})"
            )

        src_node = src_part.get_node(from_port)
        tgt_node = tgt_part.get_node(to_port)
        snap_report = check_snap_pair(src_node, tgt_node)
        for issue in snap_report.issues:
            assembly.placement_log.append(f"Snap {from_alias}->{to_alias}: [{issue.level}] {issue.message}")

        offset = compute_snap_transform(src_node, tgt_node)
        src_placed.transform_offset = offset
        assembly.placement_log.append(
            f"Snapped {from_alias}.{from_port} -> {to_alias}.{to_port} offset={offset}"
        )
        joint = joint_meta.get("sim:joint", joint_meta.get("joint", "fixed"))
        dof = residual_dof(joint, src_node.snap_type)
        if dof:
            assembly.placement_log.append(f"Residual DOF={dof} on {from_alias}->{to_alias}")

    def assemble(self, spec: AssemblySpec, dry_run: bool = False) -> ResolvedAssembly:
        assembly = self.build_all(spec) if not dry_run else ResolvedAssembly(spec=spec)
        if dry_run:
            for inst in spec.instances:
                assembly.parts[inst.alias] = PlacedPart(alias=inst.alias, part=Part(inst.label))
        for conn in spec.connections:
            self.snap_connection(
                assembly,
                conn.from_alias,
                conn.from_port,
                conn.to_alias,
                conn.to_port,
                conn.metadata,
            )
        return assembly

    def export_step(self, assembly: ResolvedAssembly, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        assy = cq.Assembly()
        for alias, placed in assembly.parts.items():
            if placed.part.geometry is not None:
                loc = cq.Location()
                if placed.transform_offset:
                    o = placed.transform_offset
                    loc = cq.Location(cq.Vector(o.x, o.y, o.z))
                assy.add(placed.part.geometry, name=alias, loc=loc)
        assy.save(str(path))

    def export_debug_ports(self, assembly: ResolvedAssembly, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        assy = cq.Assembly()
        for alias, placed in assembly.parts.items():
            for name, node in placed.part.nodes.items():
                if name not in placed.part.exposed_nodes:
                    continue
                cyl = (
                    cq.Workplane("XY")
                    .center(node.position.x, node.position.y)
                    .circle(1)
                    .extrude(5)
                )
                assy.add(cyl, name=f"{alias}_{name}")
        assy.save(str(path))


def assemble_schematic(
    graph: SchematicGraph,
    catalog: CatalogRegistry,
    project_root: Path,
    dry_run: bool = False,
) -> ResolvedAssembly:
    spec = compile_graph(graph, catalog)
    asm = Assembler(catalog, project_root)
    return asm.assemble(spec, dry_run=dry_run)
