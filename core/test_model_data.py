import unittest
from sscad.core.model_data import Node, Part, Axis, Vector, Rotation


class TestVector(unittest.TestCase):
    def test_vector_string(self):
        a = Vector(1, 1, 1)
        self.assertEqual(a.__repr__(), "Vector(x:1, y:1, z:1)",
                         "representation incorrect")
        pass

    def test_vector_tuple(self):
        a = Vector(1, 2, 3)
        self.assertEqual(a.as_tuple(), (1, 2, 3), "tuple not correct")
        pass


class TestPartNodes(unittest.TestCase):

    def test_node_add(self):
        part = Part("motor")

        node = Node(
            "shaft",
            Vector(0, 0, 0),
        )

        part.add_node(node)

        self.assertEqual(
            part.get_node("shaft"),
            node
        )
        pass


if __name__ == "__main__":
    unittest.main()
