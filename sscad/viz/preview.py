from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Optional

from sscad.ir.assembly_spec import ResolvedAssembly


def render_plantuml(schematic_path: Path, output_dir: Optional[Path] = None) -> Optional[Path]:
    """Render schematic to PNG via plantuml if available."""
    output_dir = output_dir or schematic_path.parent / "build"
    output_dir.mkdir(parents=True, exist_ok=True)
    plantuml = shutil.which("plantuml")
    if not plantuml:
        return None
    subprocess.run(
        [plantuml, "-tpng", "-o", str(output_dir), str(schematic_path)],
        check=False,
        capture_output=True,
    )
    png = output_dir / (schematic_path.stem + ".png")
    return png if png.exists() else None


def export_assembly_gltf(assembly: ResolvedAssembly, path: Path) -> bool:
    """Export resolved assembly to GLTF for 3D preview."""
    try:
        import cadquery as cq

        assy = cq.Assembly()
        for alias, placed in assembly.parts.items():
            if placed.part.geometry is not None:
                assy.add(placed.part.geometry, name=alias)
        path.parent.mkdir(parents=True, exist_ok=True)
        assy.save(str(path), exportType="GLTF")
        return True
    except Exception:
        return False


def view_report(schematic_path: Path, assembly: Optional[ResolvedAssembly] = None) -> str:
    lines = [f"Schematic: {schematic_path}"]
    png = render_plantuml(schematic_path)
    if png:
        lines.append(f"2D render: {png}")
    else:
        lines.append("2D render: plantuml not installed (skipped)")
    if assembly:
        lines.append(f"3D parts: {len(assembly.parts)}")
        for log in assembly.placement_log[:10]:
            lines.append(f"  {log}")
    return "\n".join(lines)
