from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Set

from sscad.catalog.loader import CatalogRegistry

from .graph import SchematicGraph


@dataclass
class ValidationIssue:
    level: str  # error | warning
    message: str
    component: Optional[str] = None
    port: Optional[str] = None


@dataclass
class ValidationReport:
    issues: List[ValidationIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(i.level == "error" for i in self.issues)

    def add(self, level: str, message: str, component=None, port=None):
        self.issues.append(ValidationIssue(level, message, component, port))


def validate_schematic(
    graph: SchematicGraph,
    catalog: Optional[CatalogRegistry] = None,
) -> ValidationReport:
    report = ValidationReport()
    connected = graph.connected_port_aliases()

    for alias, comp in graph.components.items():
        if catalog and not catalog.has_type(comp.type_name):
            report.add("error", f"Unknown type '{comp.type_name}'", component=alias)

        for port_alias, port in comp.ports.items():
            if port_alias not in connected and not port.erc_no_connect:
                if port.name != "NC":
                    report.add(
                        "error",
                        f"Unused port '{port.name}' ({port_alias}) not connected",
                        component=alias,
                        port=port.name,
                    )

    for conn in graph.connections:
        from_port = graph.get_port(conn.from_alias)
        to_port = graph.get_port(conn.to_alias)
        if from_port is None:
            report.add("error", f"Unknown port alias '{conn.from_alias}' in connection")
        if to_port is None:
            report.add("error", f"Unknown port alias '{conn.to_alias}' in connection")
        if not conn.net:
            report.add("warning", f"Connection {conn.id} has no net label")

    for net_name, conns in graph.nets().items():
        port_aliases: Set[str] = set()
        for c in conns:
            port_aliases.add(c.from_alias)
            port_aliases.add(c.to_alias)
        if len(port_aliases) < 2 and net_name not in ("NC", ""):
            report.add("warning", f"Net '{net_name}' has fewer than 2 unique ports")

    return report
