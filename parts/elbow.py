import cadquery as cq

from sscad.core.model_data import Part, Vector
from sscad.cq.builder import PartBuilder, node


class ElbowBuilder(PartBuilder):
    catalog_type = "elbow"

    def build(self, params=None) -> Part:
        part = Part("elbow")
        body = cq.Workplane("XY").box(30, 30, 30)

        @node("A", snap_code="DN25", behavior="connects")
        def port_a():
            return (0, 0, 0)

        @node("B", snap_code="DN25", behavior="connects")
        def port_b():
            return (30, 0, 0)

        part.geometry = body
        part.register_nodes([port_a(), port_b()])
        part.expose(["A", "B"])
        self._apply_catalog_defaults(part)
        return part
