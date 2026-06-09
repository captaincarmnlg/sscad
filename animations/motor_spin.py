"""Example codable animation for motor_pump schematic."""
from pathlib import Path

from sscad.animation import Animation

ROOT = Path(__file__).resolve().parents[1]

anim = Animation(ROOT / "examples/motor_pump.puml")
anim.add_revolute("M_shaft - C_in", angle=lambda t: 360 * t)

if __name__ == "__main__":
    frames = anim.render_frames(ROOT / "build" / "anim", duration=1.0, fps=5)
    print(f"Rendered {len(frames)} frames")
