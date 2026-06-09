from __future__ import annotations

from sscad.catalog.loader import CatalogRegistry
from sscad.schematic.graph import SchematicGraph

from .assembly_spec import AssemblySpec, ConnectionSpec, InstanceSpec


def _port_name_for_alias(graph: SchematicGraph, port_alias: str) -> tuple[str, str]:
    for comp_alias, comp in graph.components.items():
        for pname, port in comp.ports.items():
            if port.alias == port_alias:
                return comp_alias, port.name
    return "", port_alias


def compile_graph(graph: SchematicGraph, catalog: CatalogRegistry) -> AssemblySpec:
    spec = AssemblySpec(version=graph.version, project=graph.project)

    for alias, comp in graph.components.items():
        try:
            ct = catalog.resolve(comp.type_name)
            builder = comp.metadata.get("builder") or ct.builder
        except KeyError:
            builder = comp.metadata.get("builder")
        spec.instances.append(
            InstanceSpec(
                alias=alias,
                label=comp.label,
                type_name=comp.type_name,
                metadata=dict(comp.metadata),
                builder=builder,
                import_path=comp.metadata.get("import:model"),
            )
        )

    for conn in graph.connections:
        from_comp, from_port = _port_name_for_alias(graph, conn.from_alias)
        to_comp, to_port = _port_name_for_alias(graph, conn.to_alias)
        spec.connections.append(
            ConnectionSpec(
                from_alias=from_comp,
                to_alias=to_comp,
                from_port=from_port,
                to_port=to_port,
                net=conn.net,
                metadata=dict(conn.metadata),
            )
        )

    return spec
