import cadquery as cq

from sscad.core.model_data import Part, Vector
from sscad.cq.builder import PartBuilder, node


class MotorBuilder(PartBuilder):
    catalog_type = "motor"

    def build(self, params=None) -> Part:
        part = Part("motor")
        body = cq.Workplane("XY").circle(25).extrude(40)

        @node("shaft", behavior="connects")
        def shaft():
            return (0, 0, 40)

        part.geometry = body
        part.register_nodes([shaft()])
        part.expose(["shaft"])
        self._apply_catalog_defaults(part)
        return part
