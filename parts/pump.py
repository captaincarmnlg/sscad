import cadquery as cq

from sscad.core.model_data import Part
from sscad.cq.builder import PartBuilder, node


class PumpBuilder(PartBuilder):
    catalog_type = "pump"

    def build(self, params=None) -> Part:
        part = Part("pump")
        body = cq.Workplane("XY").box(40, 40, 30)

        @node("drive", behavior="connects")
        def drive():
            return (0, 0, 30)

        part.geometry = body
        part.register_nodes([drive()])
        part.expose(["drive"])
        self._apply_catalog_defaults(part)
        return part
