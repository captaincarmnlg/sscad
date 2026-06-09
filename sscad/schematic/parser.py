from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

from .graph import Component, Connection, Port, SchematicGraph

COMPONENT_RE = re.compile(
    r'component\s+"([^"]+)"\s+as\s+(\w+)\s+<<sscad:([^>]+)>>',
    re.IGNORECASE,
)
PORT_IN_RE = re.compile(r'portin\s+"([^"]+)"\s+as\s+(\w+)', re.IGNORECASE)
PORT_OUT_RE = re.compile(r'portout\s+"([^"]+)"\s+as\s+(\w+)', re.IGNORECASE)
PORT_BI_RE = re.compile(r'port\s+"([^"]+)"\s+as\s+(\w+)', re.IGNORECASE)
CONNECTION_RE = re.compile(
    r"(\w+)\s*-+>+\s*(\w+)\s*:\s*(.+)",
    re.IGNORECASE,
)
HEADER_VERSION_RE = re.compile(r"SSCAD_META\s+version=(\d+)", re.IGNORECASE)
HEADER_PROJECT_RE = re.compile(r"project=(\w+)", re.IGNORECASE)
NOTE_RE = re.compile(
    r"note\s+(?:right|left|top|bottom)\s+of\s+(\w+)\s*\n(.*?)end\s+note",
    re.IGNORECASE | re.DOTALL,
)
STEREO_TAG_RE = re.compile(r"<<([^>:]+):([^>]+)>>")


def _parse_metadata_block(text: str) -> Dict[str, str]:
    meta: Dict[str, str] = {}
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("'"):
            continue
        if ":" in line:
            key, _, val = line.partition(":")
            meta[key.strip()] = val.strip()
        elif "=" in line:
            key, _, val = line.partition("=")
            meta[key.strip()] = val.strip()
    return meta


def _parse_connection_label(label: str) -> Tuple[str, Dict[str, str]]:
    net = ""
    metadata: Dict[str, str] = {}
    for match in STEREO_TAG_RE.finditer(label):
        ns, value = match.group(1), match.group(2)
        if ns == "net":
            net = value
        else:
            metadata[f"{ns}:{value.split('=')[0]}"] = value if "=" not in value else value.split("=", 1)[1]
            if "=" in value:
                k, v = value.split("=", 1)
                metadata[f"{ns}:{k}"] = v
            else:
                metadata[ns] = value
    label = label.strip()
    if not net and label.startswith("<<net:"):
        m = re.search(r"<<net:([^>]+)>>", label)
        if m:
            net = m.group(1)
    return net, metadata


def parse_schematic(path: str | Path) -> SchematicGraph:
    text = Path(path).read_text(encoding="utf-8")
    return parse_schematic_text(text)


def parse_schematic_text(text: str) -> SchematicGraph:
    graph = SchematicGraph()
    lines = text.splitlines()
    current_component: Component | None = None
    in_component_block = False
    brace_depth = 0

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        meta_line = line.lstrip("'").strip()
        if line.startswith("'") and "SSCAD_META" not in meta_line:
            continue

        if "SSCAD_META" in meta_line or "SSCAD_Header" in meta_line:
            line = meta_line
            vm = HEADER_VERSION_RE.search(line)
            if vm:
                graph.version = int(vm.group(1))
            pm = HEADER_PROJECT_RE.search(line)
            if pm:
                graph.project = pm.group(1)
            continue

        cm = COMPONENT_RE.search(line)
        if cm:
            label, alias, type_name = cm.groups()
            current_component = Component(label=label, alias=alias, type_name=type_name)
            graph.components[alias] = current_component
            in_component_block = "{" in line
            brace_depth = line.count("{") - line.count("}")
            continue

        if in_component_block and current_component:
            if "}" in line:
                brace_depth += line.count("{") - line.count("}")
                if brace_depth <= 0:
                    in_component_block = False
                    current_component = None
                    brace_depth = 0
                continue
            for port_re, direction in (
                (PORT_IN_RE, "in"),
                (PORT_OUT_RE, "out"),
                (PORT_BI_RE, "bidirectional"),
            ):
                pm = port_re.search(line)
                if pm:
                    name, port_alias = pm.groups()
                    port = Port(
                        name=name,
                        alias=port_alias,
                        direction=direction,
                        component_alias=current_component.alias,
                    )
                    current_component.ports[port_alias] = port
                    break
            continue

        conn_m = CONNECTION_RE.match(line)
        if conn_m:
            from_alias, to_alias, label = conn_m.groups()
            net, meta = _parse_connection_label(label)
            graph.connections.append(
                Connection(from_alias=from_alias, to_alias=to_alias, net=net, metadata=meta)
            )

    for match in NOTE_RE.finditer(text):
        alias, body = match.group(1), match.group(2)
        meta = _parse_metadata_block(body)
        if alias in graph.components:
            graph.components[alias].metadata.update(meta)

    return graph
