from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Union

Number = Union[int, float]


class SnapType(str, Enum):
    FIXED = "fixed"
    ROTATABLE = "rotatable"
    SLIDING = "sliding"
    FREE = "free"


class NodeBehavior(str, Enum):
    PENETRATES = "penetrates"
    RECEIVES_PENETRATION = "receives_penetration"
    MATES_FLUSH = "mates_flush"
    INSERTS_INTO = "inserts_into"
    CONNECTS = "connects"


class NodeSource(str, Enum):
    CADQUERY = "cadquery"
    CATALOG = "catalog"
    PENETRATION_GENERATED = "penetration_generated"


@dataclass(frozen=True)
class Vector:
    """3D vector used for positions and directions in 3D space."""

    x: Number
    y: Number
    z: Number

    def as_tuple(self):
        return (self.x, self.y, self.z)

    def __add__(self, other: "Vector") -> "Vector":
        return Vector(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: "Vector") -> "Vector":
        return Vector(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: Number) -> "Vector":
        return Vector(self.x * scalar, self.y * scalar, self.z * scalar)

    def dot(self, other: "Vector") -> float:
        return float(self.x * other.x + self.y * other.y + self.z * other.z)

    def cross(self, other: "Vector") -> "Vector":
        return Vector(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )

    def magnitude(self) -> float:
        return (self.x ** 2 + self.y ** 2 + self.z ** 2) ** 0.5

    def normalize(self) -> "Vector":
        m = self.magnitude()
        if m == 0:
            return Vector(0, 0, 1)
        return Vector(self.x / m, self.y / m, self.z / m)

    def __repr__(self):
        return f"Vector(x:{self.x}, y:{self.y}, z:{self.z})"


@dataclass(frozen=True)
class Axis:
    """A directional axis in 3D space with semantic meaning."""

    direction: Vector = field(default_factory=lambda: Vector(0, 0, 1))
    description: str = "default"

    def __repr__(self):
        return f"Axis(desc:{self.description} direction:({self.direction!r}))"


@dataclass
class SnapRestriction:
    allowed_snap_codes: List[str] = field(default_factory=list)
    axis_must_align: bool = True
    limits: Optional[tuple] = None


@dataclass
class Node:
    """Connection point with local coordinate system and snap metadata."""

    name: str
    position: Vector
    x_axis: Axis = field(default_factory=lambda: Axis(Vector(1, 0, 0), "x"))
    y_axis: Axis = field(default_factory=lambda: Axis(Vector(0, 1, 0), "y"))
    z_axis: Axis = field(default_factory=lambda: Axis(Vector(0, 0, 1), "z"))
    behavior: NodeBehavior = NodeBehavior.CONNECTS
    snap_codes: List[str] = field(default_factory=list)
    snap_type: SnapType = SnapType.FIXED
    dof: int = 0
    restrictions: SnapRestriction = field(default_factory=SnapRestriction)
    source: NodeSource = NodeSource.CADQUERY
    erc_flags: Dict[str, Any] = field(default_factory=dict)

    @property
    def axis(self) -> Vector:
        return self.z_axis.direction.normalize()


class Part:
    def __init__(self, name: str):
        self.name = name
        self.nodes: Dict[str, Node] = {}
        self.geometry = None
        self.exposed_nodes: Set[str] = set()
        self.metadata: Dict[str, Any] = {}
        self.world_transform = None
        self.catalog_type: Optional[str] = None

    def add_node(self, node: Node):
        self.nodes[node.name] = node

    def get_node(self, name: str) -> Node:
        return self.nodes[name]

    def expose(self, names: List[str]):
        self.exposed_nodes.update(names)

    def register_nodes(self, node_defs: List[Node]):
        for n in node_defs:
            self.add_node(n)


@dataclass(frozen=True)
class Rotation:
    """Euler rotation (degrees)."""

    rx: float = 0.0
    ry: float = 0.0
    rz: float = 0.0

    @staticmethod
    def identity():
        return Rotation(0, 0, 0)

    @staticmethod
    def rotate_x(deg: float):
        return Rotation(deg, 0, 0)

    @staticmethod
    def rotate_y(deg: float):
        return Rotation(0, deg, 0)

    @staticmethod
    def rotate_z(deg: float):
        return Rotation(0, 0, deg)

    def __repr__(self):
        return f"Rotation(rx:{self.rx}, ry:{self.ry}, rz:{self.rz})"


def compute_snap_transform(source: Node, target: Node):
    """Compute translation to align source node to target node."""
    offset = target.position - source.position
    return offset
