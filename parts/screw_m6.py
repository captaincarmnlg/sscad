import cadquery as cq

from sscad.core.model_data import Part
from sscad.cq.builder import PartBuilder, node


class ScrewM6Builder(PartBuilder):
    catalog_type = "screw_m6"

    def build(self, params=None) -> Part:
        part = Part("screw_m6")
        body = (
            cq.Workplane("XY")
            .circle(3)
            .extrude(20)
        )

        @node("tip", snap_code="M6", behavior="penetrates")
        def tip():
            return (0, 0, 20)

        part.geometry = body
        part.register_nodes([tip()])
        part.expose(["tip"])
        self._apply_catalog_defaults(part)
        return part
