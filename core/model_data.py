from dataclasses import dataclass, field
from typing import Union
import cadquery as cq
Number = Union[int, float]


@dataclass(frozen=True)
class Vector:
    """
    3D vector used for positions and directions in 3D space.
    """
    x: Number
    y: Number
    z: Number

    def as_tuple(self):
        return (self.x, self.y, self.z)

    def __repr__(self):
        return f"Vector(x:{self.x}, y:{self.y}, z:{self.z})"


@dataclass(frozen=True)
class Axis:
    """
    A directional axis in 3D space with semantic meaning.
    """

    direction: Vector = Vector(0, 0, 0)
    description: str = "default"

    def __repr__(self):
        return f"Axis(desc:{self.description} direction:({self.direction.__repr__()}))"


@dataclass
class Node:
    """
    A connection point in 3D space with a local coordinate system.

    Used for snapping parts together.
    """

    name: str

    position: Vector

    # Local orientation axes (defines direction of the node)
    x_axis: Axis = Axis()
    y_axis: Axis = Axis()
    z_axis: Axis = Axis()


class Part:
    def __init__(self, name: str):
        self.name = name
        self.nodes = {}

    def add_node(self, node: Node):
        self.nodes[node.name] = node

    def get_node(self, name: str):
        return self.nodes[name]


@dataclass(frozen=True)
class Rotation:
    """
    Euler rotation (degrees).
    Used for optional orientation offsets on nodes.
    """

    rx: float = 0.0  # rotation around X axis
    ry: float = 0.0  # rotation around Y axis
    rz: float = 0.0  # rotation around Z axis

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
