import unittest

from sscad.core.model_data import (
    Node,
    NodeBehavior,
    Part,
    Rotation,
    Vector,
    compute_snap_transform,
)


class TestVector(unittest.TestCase):
    def test_math(self):
        a = Vector(1, 0, 0)
        b = Vector(0, 1, 0)
        self.assertEqual(a.dot(b), 0)
        c = a.cross(b)
        self.assertEqual(c.z, 1)
        self.assertAlmostEqual(a.normalize().magnitude(), 1.0)

    def test_repr(self):
        self.assertEqual(repr(Vector(1, 2, 3)), "Vector(x:1, y:2, z:3)")


class TestRotation(unittest.TestCase):
    def test_identity(self):
        r = Rotation.identity()
        self.assertEqual(r.rx, 0)


class TestSnap(unittest.TestCase):
    def test_snap_transform(self):
        src = Node("a", Vector(1, 0, 0))
        tgt = Node("b", Vector(5, 0, 0))
        offset = compute_snap_transform(src, tgt)
        self.assertEqual(offset, Vector(4, 0, 0))


class TestPart(unittest.TestCase):
    def test_nodes(self):
        part = Part("motor")
        node = Node("shaft", Vector(0, 0, 0), behavior=NodeBehavior.CONNECTS)
        part.add_node(node)
        part.expose(["shaft"])
        self.assertEqual(part.get_node("shaft"), node)


if __name__ == "__main__":
    unittest.main()
