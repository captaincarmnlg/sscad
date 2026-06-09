import unittest
from pathlib import Path

from sscad.catalog.loader import CatalogRegistry

ROOT = Path(__file__).resolve().parents[2]


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.catalog = CatalogRegistry()
        self.catalog.load_directory(ROOT / "catalog")

    def test_inheritance(self):
        screw = self.catalog.resolve("screw_m6")
        self.assertEqual(screw.snap.get("behavior"), "penetrates")
        self.assertIn("M6", screw.snap.get("default_codes", []))

    def test_plate_ports(self):
        plate = self.catalog.resolve("plate")
        self.assertIn("mount_A", plate.ports)
        self.assertEqual(plate.ports["mount_A"].get("behavior"), "receives_penetration")


if __name__ == "__main__":
    unittest.main()
