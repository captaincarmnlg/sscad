from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Port:
    name: str
    alias: str
    direction: str = "bidirectional"
    component_alias: str = ""
    erc_no_connect: bool = False


@dataclass
class Component:
    label: str
    alias: str
    type_name: str
    ports: Dict[str, Port] = field(default_factory=dict)
    metadata: Dict[str, str] = field(default_factory=dict)


@dataclass
class Connection:
    from_alias: str
    to_alias: str
    net: str = ""
    metadata: Dict[str, str] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return f"{self.from_alias} - {self.to_alias}"


@dataclass
class SchematicGraph:
    version: int = 1
    project: str = ""
    components: Dict[str, Component] = field(default_factory=dict)
    connections: List[Connection] = field(default_factory=list)
    metadata: Dict[str, str] = field(default_factory=dict)

    def get_port(self, alias: str) -> Optional[Port]:
        for comp in self.components.values():
            for port in comp.ports.values():
                if port.alias == alias:
                    return port
        return None

    def nets(self) -> Dict[str, List[Connection]]:
        result: Dict[str, List[Connection]] = {}
        for conn in self.connections:
            result.setdefault(conn.net, []).append(conn)
        return result

    def connected_port_aliases(self) -> set:
        aliases = set()
        for conn in self.connections:
            aliases.add(conn.from_alias)
            aliases.add(conn.to_alias)
        return aliases
