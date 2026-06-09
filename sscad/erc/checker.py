from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from sscad.catalog.loader import CatalogRegistry
from sscad.core.model_data import NodeBehavior, Part
from sscad.ir.assembly_spec import ResolvedAssembly
from sscad.schematic.graph import SchematicGraph
from sscad.schematic.validate import ValidationReport, validate_schematic
from sscad.snap.compatibility import check_snap_pair


@dataclass
class ERCIssue:
    level: str
    message: str
    component: Optional[str] = None
    port: Optional[str] = None


@dataclass
class ERCReport:
    issues: List[ERCIssue] = field(default_factory=list)
    schematic_report: Optional[ValidationReport] = None

    @property
    def ok(self) -> bool:
        if self.schematic_report and not self.schematic_report.ok:
            return False
        return not any(i.level == "error" for i in self.issues)

    def add(self, level: str, message: str, component=None, port=None):
        self.issues.append(ERCIssue(level, message, component, port))


def erc_schematic(graph: SchematicGraph, catalog: CatalogRegistry) -> ERCReport:
    report = ERCReport()
    report.schematic_report = validate_schematic(graph, catalog)
    for issue in report.schematic_report.issues:
        report.add(issue.level, issue.message, issue.component, issue.port)
    return report


def erc_build(
    graph: SchematicGraph,
    catalog: CatalogRegistry,
    assembly: ResolvedAssembly,
) -> ERCReport:
    report = erc_schematic(graph, catalog)
    connected = graph.connected_port_aliases()

    for alias, comp in graph.components.items():
        placed = assembly.parts.get(alias)
        if placed is None:
            report.add("error", f"No built part for component '{alias}'", component=alias)
            continue
        part: Part = placed.part
        catalog_ports = set(catalog.port_names(comp.type_name)) if catalog.has_type(comp.type_name) else set()

        for port_alias, port in comp.ports.items():
            if port_alias not in connected and not port.erc_no_connect:
                if port.name != "NC":
                    pass  # already in schematic validation

            if port.name in part.exposed_nodes or port.name in catalog_ports:
                if port.name not in part.exposed_nodes:
                    if port.name in catalog_ports and port.name not in part.nodes:
                        report.add(
                            "warning",
                            f"Schematic port '{port.name}' will use catalog/penetration node",
                            component=alias,
                            port=port.name,
                        )
                elif port.name not in part.nodes:
                    report.add(
                        "error",
                        f"Schematic port '{port.name}' has no CadQuery node",
                        component=alias,
                        port=port.name,
                    )

        for exposed in part.exposed_nodes:
            port_names = {p.name for p in comp.ports.values()}
            if exposed not in port_names:
                report.add(
                    "error",
                    f"Exposed node '{exposed}' has no schematic port",
                    component=alias,
                    port=exposed,
                )

    for conn in graph.connections:
        from_port = graph.get_port(conn.from_alias)
        to_port = graph.get_port(conn.to_alias)
        if from_port is None or to_port is None:
            continue
        from_part = assembly.parts.get(from_port.component_alias)
        to_part = assembly.parts.get(to_port.component_alias)
        if from_part is None or to_part is None:
            continue
        try:
            src_node = from_part.part.get_node(from_port.name)
            tgt_node = to_part.part.get_node(to_port.name)
        except KeyError:
            continue
        snap_report = check_snap_pair(src_node, tgt_node)
        for issue in snap_report.issues:
            report.add(
                issue.level,
                f"{conn.from_alias}->{conn.to_alias}: {issue.message}",
                component=from_port.component_alias,
            )

        if src_node.behavior == NodeBehavior.PENETRATES:
            if tgt_node.behavior != NodeBehavior.RECEIVES_PENETRATION:
                report.add(
                    "error",
                    f"Penetration target must receive_penetration at {to_port.component_alias}.{to_port.name}",
                )

    return report
