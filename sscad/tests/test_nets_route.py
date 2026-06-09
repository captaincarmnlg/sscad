import unittest
from pathlib import Path

from sscad.assemble.assembler import assemble_schematic
from sscad.catalog.loader import CatalogRegistry
from sscad.ir.compiler import compile_graph
from sscad.nets.model import build_nets_from_spec, run_net_drc
from sscad.route.autoroute import auto_route_assembly
from sscad.schematic.parser import parse_schematic

ROOT = Path(__file__).resolve().parents[2]


class TestNetsRoute(unittest.TestCase):
    def setUp(self):
        self.catalog = CatalogRegistry()
        self.catalog.load_directory(ROOT / "catalog")

    def test_net_drc_dn_mismatch(self):
        from sscad.ir.assembly_spec import ConnectionSpec
        from sscad.nets.model import NetProperties

        conn = ConnectionSpec("V1", "E1", "B", "A", "DN25_WATER", {"pipe:dn": "32"})
        nets = {
            "DN25_WATER": NetProperties(name="DN25_WATER", dn=25, connections=[conn]),
        }
        report = run_net_drc(nets, {})
        self.assertFalse(report.ok)

    def test_auto_route(self):
        graph = parse_schematic(ROOT / "examples/piping_tee.puml")
        spec = compile_graph(graph, self.catalog)
        asm = assemble_schematic(graph, self.catalog, ROOT)
        nets = {}
        for conn in spec.connections:
            nets.setdefault(conn.net, []).append((conn.from_alias, conn.from_port))
            nets.setdefault(conn.net, []).append((conn.to_alias, conn.to_port))
        plans = auto_route_assembly(asm, nets)
        self.assertIn("DN25_WATER", plans)


if __name__ == "__main__":
    unittest.main()
