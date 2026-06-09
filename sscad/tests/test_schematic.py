import unittest
from pathlib import Path

from sscad.catalog.loader import CatalogRegistry
from sscad.schematic.parser import parse_schematic
from sscad.schematic.validate import validate_schematic

ROOT = Path(__file__).resolve().parents[2]


class TestSchematicParser(unittest.TestCase):
    def test_motor_pump_parse(self):
        graph = parse_schematic(ROOT / "examples/motor_pump.puml")
        self.assertEqual(graph.project, "motor_pump")
        self.assertIn("M", graph.components)
        self.assertEqual(graph.components["M"].type_name, "motor")
        self.assertEqual(len(graph.connections), 2)
        self.assertEqual(graph.connections[0].net, "MECH_SHAFT")

    def test_plate_screws_connections(self):
        graph = parse_schematic(ROOT / "examples/plate_screws.puml")
        self.assertEqual(len(graph.components), 5)
        self.assertEqual(len(graph.connections), 4)

    def test_validate_motor_pump(self):
        catalog = CatalogRegistry()
        catalog.load_directory(ROOT / "catalog")
        graph = parse_schematic(ROOT / "examples/motor_pump.puml")
        report = validate_schematic(graph, catalog)
        self.assertTrue(report.ok, [i.message for i in report.issues])


if __name__ == "__main__":
    unittest.main()
