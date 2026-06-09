from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from sscad.ir.assembly_spec import AssemblySpec, ConnectionSpec
from sscad.schematic.graph import SchematicGraph


@dataclass
class NetProperties:
    name: str
    medium: str = ""
    dn: Optional[int] = None
    fluid: str = ""
    pressure_max: Optional[float] = None
    connections: List[ConnectionSpec] = field(default_factory=list)

    @property
    def port_pairs(self) -> Set[str]:
        pairs: Set[str] = set()
        for c in self.connections:
            pairs.add(f"{c.from_alias}.{c.from_port}")
            pairs.add(f"{c.to_alias}.{c.to_port}")
        return pairs


@dataclass
class NetDRCReport:
    issues: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues


def build_nets_from_spec(spec: AssemblySpec) -> Dict[str, NetProperties]:
    nets: Dict[str, NetProperties] = {}
    for conn in spec.connections:
        net_name = conn.net or "UNNAMED"
        if net_name not in nets:
            nets[net_name] = NetProperties(name=net_name)
        nets[net_name].connections.append(conn)
        if "pipe:dn" in conn.metadata:
            nets[net_name].dn = int(conn.metadata["pipe:dn"])
        if "fluid" in conn.metadata:
            nets[net_name].fluid = conn.metadata["fluid"]
    return nets


def build_nets_from_graph(graph: SchematicGraph) -> Dict[str, NetProperties]:
    from sscad.catalog.loader import CatalogRegistry
    from sscad.ir.compiler import compile_graph

    spec = compile_graph(graph, CatalogRegistry())
    return build_nets_from_spec(spec)


def run_net_drc(nets: Dict[str, NetProperties], component_meta: Optional[Dict] = None) -> NetDRCReport:
    report = NetDRCReport()
    component_meta = component_meta or {}
    for name, net in nets.items():
        if name in ("NC", "UNNAMED", ""):
            continue
        dns: Set[int] = set()
        fluids: Set[str] = set()
        if net.dn:
            dns.add(net.dn)
        if net.fluid:
            fluids.add(net.fluid)
        for conn in net.connections:
            if "pipe:dn" in conn.metadata:
                dns.add(int(conn.metadata["pipe:dn"]))
            for alias in (conn.from_alias, conn.to_alias):
                meta = component_meta.get(alias, {})
                if "pipe:dn" in meta:
                    dns.add(int(meta["pipe:dn"]))
                if "fluid" in meta:
                    fluids.add(meta["fluid"])
        if len(dns) > 1:
            report.issues.append(f"Net '{name}': DN mismatch {dns}")
        if len(fluids) > 1:
            report.warnings.append(f"Net '{name}': fluid mismatch {fluids}")
        if len(net.port_pairs) < 2:
            report.warnings.append(f"Net '{name}': fewer than 2 ports")
    return report
