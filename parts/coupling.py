import cadquery as cq

from sscad.core.model_data import Part
from sscad.cq.builder import PartBuilder, node


class CouplingBuilder(PartBuilder):
    catalog_type = "coupling"

    def build(self, params=None) -> Part:
        part = Part("coupling")
        body = cq.Workplane("XY").circle(15).extrude(30)

        @node("input", behavior="connects")
        def input_port():
            return (0, 0, 0)

        @node("output", behavior="connects")
        def output_port():
            return (0, 0, 30)

        part.geometry = body
        part.register_nodes([input_port(), output_port()])
        part.expose(["input", "output"])
        self._apply_catalog_defaults(part)
        return part
