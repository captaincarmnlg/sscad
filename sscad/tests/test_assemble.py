import unittest
from pathlib import Path

from sscad.assemble.assembler import assemble_schematic
from sscad.catalog.loader import CatalogRegistry
from sscad.erc.checker import erc_build
from sscad.schematic.parser import parse_schematic
from sscad.snap.compatibility import snap_codes_compatible
from sscad.core.model_data import Node, Vector

ROOT = Path(__file__).resolve().parents[2]


class TestAssemble(unittest.TestCase):
    def setUp(self):
        self.catalog = CatalogRegistry()
        self.catalog.load_directory(ROOT / "catalog")

    def test_plate_screws_assemble(self):
        graph = parse_schematic(ROOT / "examples/plate_screws.puml")
        asm = assemble_schematic(graph, self.catalog, ROOT)
        self.assertEqual(len(asm.parts), 5)
        self.assertTrue(any("Penetration" in log for log in asm.placement_log))

    def test_erc_build_plate(self):
        graph = parse_schematic(ROOT / "examples/plate_screws.puml")
        asm = assemble_schematic(graph, self.catalog, ROOT)
        report = erc_build(graph, self.catalog, asm)
        errors = [i for i in report.issues if i.level == "error"]
        self.assertEqual(len(errors), 0, [e.message for e in errors])

    def test_snap_codes(self):
        a = Node("a", Vector(0, 0, 0), snap_codes=["M6"])
        b = Node("b", Vector(0, 0, 0), snap_codes=["M6"])
        self.assertTrue(snap_codes_compatible(a, b))


if __name__ == "__main__":
    unittest.main()
