from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class InstanceSpec:
    alias: str
    label: str
    type_name: str
    metadata: Dict[str, str] = field(default_factory=dict)
    builder: Optional[str] = None
    import_path: Optional[str] = None


@dataclass
class ConnectionSpec:
    from_alias: str
    to_alias: str
    from_port: str
    to_port: str
    net: str
    metadata: Dict[str, str] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return f"{self.from_alias}.{self.from_port} - {self.to_alias}.{self.to_port}"


@dataclass
class AssemblySpec:
    version: int = 1
    project: str = ""
    instances: List[InstanceSpec] = field(default_factory=list)
    connections: List[ConnectionSpec] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PlacedPart:
    alias: str
    part: Any
    transform_offset: Any = None
    penetrations: List[str] = field(default_factory=list)


@dataclass
class ResolvedAssembly:
    spec: AssemblySpec
    parts: Dict[str, PlacedPart] = field(default_factory=dict)
    placement_log: List[str] = field(default_factory=list)
