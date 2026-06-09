from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from sscad.core.model_data import Part, Vector
from sscad.ir.assembly_spec import ResolvedAssembly


@dataclass
class RouteSegment:
    start: Vector
    end: Vector
    net: str
    part_alias: str = ""


@dataclass
class RoutePlan:
    segments: List[RouteSegment] = field(default_factory=list)
    elbows: List[Tuple[Vector, str]] = field(default_factory=list)
    inserted_parts: List[str] = field(default_factory=list)


def _manhattan_path(start: Vector, end: Vector) -> List[Vector]:
    """Orthogonal path: move X then Y then Z."""
    return [start, Vector(end.x, start.y, start.z), Vector(end.x, end.y, start.z), end]


def auto_route_net(
    assembly: ResolvedAssembly,
    net_name: str,
    endpoint_aliases: List[Tuple[str, str]],
) -> RoutePlan:
    """Place orthogonal pipe segments between resolved snap points on a net."""
    plan = RoutePlan()
    points: List[Vector] = []
    for alias, port in endpoint_aliases:
        placed = assembly.parts.get(alias)
        if placed is None:
            continue
        node = placed.part.get_node(port)
        pos = node.position
        if placed.transform_offset:
            pos = pos + placed.transform_offset
        points.append(pos)

    if len(points) < 2:
        return plan

    for i in range(len(points) - 1):
        path = _manhattan_path(points[i], points[i + 1])
        for j in range(len(path) - 1):
            plan.segments.append(
                RouteSegment(start=path[j], end=path[j + 1], net=net_name)
            )
        if len(path) > 2:
            plan.elbows.append((path[1], net_name))
            if len(path) > 3:
                plan.elbows.append((path[2], net_name))

    plan.inserted_parts.append(f"route:auto:{net_name}")
    return plan


def auto_route_assembly(assembly: ResolvedAssembly, nets: Dict[str, list]) -> Dict[str, RoutePlan]:
    """nets: net_name -> list of (alias, port_name) endpoint pairs."""
    plans: Dict[str, RoutePlan] = {}
    for net_name, endpoints in nets.items():
        if net_name in ("NC", ""):
            continue
        plans[net_name] = auto_route_net(assembly, net_name, endpoints)
    return plans
