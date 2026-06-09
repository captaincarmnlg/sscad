from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, List, Optional

from sscad.assemble.assembler import assemble_schematic
from sscad.catalog.loader import CatalogRegistry
from sscad.project import load_project
from sscad.schematic.parser import parse_schematic
from sscad.sim.kinematics import build_kinematic_tree, simulate_step


class AnimationFrame:
    def __init__(self, t: float, assembly):
        self.t = t
        self.assembly = assembly


class Animation:
    def __init__(self, schematic: str | Path, catalog: Optional[CatalogRegistry] = None):
        from sscad.project import find_project_root

        project = load_project(find_project_root(Path(schematic).parent))
        self.schematic_path = Path(schematic)
        self.catalog = catalog or CatalogRegistry()
        for d in project.catalog_dirs:
            if d.exists():
                self.catalog.load_directory(d)
        self.graph = parse_schematic(self.schematic_path)
        self._tracks: List[tuple] = []
        self.project = project

    def add_revolute(self, connection_id: str, angle: Callable[[float], float]):
        self._tracks.append((connection_id, angle))

    def frame_at(self, t: float):
        assembly = assemble_schematic(self.graph, self.catalog, self.project.root)
        tree = build_kinematic_tree(self.graph)
        states: Dict[str, float] = {}
        for conn_id, fn in self._tracks:
            states[conn_id] = fn(t)
        return simulate_step(assembly, tree, t)

    def render_frames(self, output_dir: Path, duration: float = 1.0, fps: int = 10) -> List[Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        paths: List[Path] = []
        steps = max(1, int(duration * fps))
        for i in range(steps):
            t = i / steps
            assembly = self.frame_at(t)
            out = output_dir / f"frame_{i:04d}.step"
            from sscad.assemble.assembler import Assembler

            Assembler(self.catalog, self.project.root).export_step(assembly, out)
            paths.append(out)
        return paths


def revolute(connection_id: str, angle: Callable[[float], float]):
    return ("revolute", connection_id, angle)
