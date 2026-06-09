from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from sscad.core.model_data import Node, NodeBehavior, SnapType


@dataclass
class SnapIssue:
    level: str
    message: str


@dataclass
class SnapReport:
    issues: List[SnapIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(i.level == "error" for i in self.issues)

    def add(self, level: str, message: str):
        self.issues.append(SnapIssue(level, message))


def snap_codes_compatible(a: Node, b: Node) -> bool:
    if not a.snap_codes or not b.snap_codes:
        return True
    return bool(set(a.snap_codes) & set(b.snap_codes))


def behaviors_compatible(source: Node, target: Node) -> bool:
    pairs = {
        (NodeBehavior.PENETRATES, NodeBehavior.RECEIVES_PENETRATION),
        (NodeBehavior.RECEIVES_PENETRATION, NodeBehavior.PENETRATES),
        (NodeBehavior.MATES_FLUSH, NodeBehavior.MATES_FLUSH),
        (NodeBehavior.INSERTS_INTO, NodeBehavior.CONNECTS),
        (NodeBehavior.CONNECTS, NodeBehavior.CONNECTS),
    }
    return (source.behavior, target.behavior) in pairs or (
        source.behavior == NodeBehavior.CONNECTS or target.behavior == NodeBehavior.CONNECTS
    )


def check_snap_pair(source: Node, target: Node) -> SnapReport:
    report = SnapReport()
    if not behaviors_compatible(source, target):
        report.add(
            "error",
            f"Behavior mismatch: {source.behavior.value} cannot mate with {target.behavior.value}",
        )
    if not snap_codes_compatible(source, target):
        report.add(
            "error",
            f"Snap code mismatch: {source.snap_codes} vs {target.snap_codes}",
        )
    if source.restrictions.axis_must_align and target.restrictions.axis_must_align:
        dot = abs(source.axis.dot(target.axis))
        if dot < 0.99:
            report.add("warning", f"Axes may not align (dot={dot:.3f})")
    return report


def residual_dof(joint_type: str, snap_type: SnapType) -> int:
    if joint_type == "revolute" or snap_type == SnapType.ROTATABLE:
        return 1
    if snap_type == SnapType.SLIDING:
        return 1
    if snap_type == SnapType.FREE:
        return 3
    return 0
