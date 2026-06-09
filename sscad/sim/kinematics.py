from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from sscad.core.model_data import Part, Rotation, Vector
from sscad.ir.assembly_spec import ResolvedAssembly
from sscad.schematic.graph import SchematicGraph


@dataclass
class JointState:
    connection_id: str
    joint_type: str
    angle: float = 0.0
    translation: float = 0.0
    limits: Optional[tuple] = None


@dataclass
class KinematicTree:
    joints: List[JointState] = field(default_factory=list)
    base_alias: str = ""


def build_kinematic_tree(graph: SchematicGraph) -> KinematicTree:
    tree = KinematicTree()
    for conn in graph.connections:
        joint_type = conn.metadata.get("sim:joint", "fixed")
        if joint_type in ("none", "fixed", ""):
            joint_type = conn.metadata.get("joint", "fixed")
        if joint_type == "revolute":
            limits = None
            if "sim:limits" in conn.metadata:
                parts = conn.metadata["sim:limits"].strip("[]").split(",")
                limits = (float(parts[0]), float(parts[1]))
            tree.joints.append(
                JointState(
                    connection_id=conn.id,
                    joint_type="revolute",
                    limits=limits,
                )
            )
    return tree


def apply_joint_states(
    assembly: ResolvedAssembly,
    tree: KinematicTree,
    states: Dict[str, float],
) -> ResolvedAssembly:
    """Forward kinematics: apply joint angles to placed parts."""
    for joint in tree.joints:
        angle = states.get(joint.connection_id, joint.angle)
        joint.angle = angle
        for conn in assembly.spec.connections:
            if f"{conn.from_alias}.{conn.from_port} - {conn.to_alias}.{conn.to_port}" != joint.connection_id:
                cid = f"{conn.from_alias} - {conn.to_alias}"
                if cid != joint.connection_id:
                    continue
            placed = assembly.parts.get(conn.from_alias)
            if placed and joint.joint_type == "revolute":
                rot = Rotation.rotate_z(angle)
                placed.part.metadata["world_rotation"] = rot
    return assembly


def simulate_step(assembly: ResolvedAssembly, tree: KinematicTree, t: float) -> ResolvedAssembly:
    states = {j.connection_id: t * 360 for j in tree.joints if j.joint_type == "revolute"}
    return apply_joint_states(assembly, tree, states)
