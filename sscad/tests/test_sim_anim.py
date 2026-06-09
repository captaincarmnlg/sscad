import unittest
from pathlib import Path

from sscad.animation.api import Animation
from sscad.schematic.parser import parse_schematic
from sscad.sim.kinematics import build_kinematic_tree

ROOT = Path(__file__).resolve().parents[2]


class TestSimAnim(unittest.TestCase):
    def test_kinematic_tree(self):
        graph = parse_schematic(ROOT / "examples/motor_pump.puml")
        tree = build_kinematic_tree(graph)
        self.assertEqual(len(tree.joints), 1)
        self.assertEqual(tree.joints[0].joint_type, "revolute")

    def test_animation_api(self):
        anim = Animation(ROOT / "examples/motor_pump.puml")
        anim.add_revolute("M_shaft - C_in", angle=lambda t: 360 * t)
        assembly = anim.frame_at(0.5)
        self.assertIsNotNone(assembly)


if __name__ == "__main__":
    unittest.main()
