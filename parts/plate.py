import cadquery as cq

from sscad.core.model_data import Part, Vector
from sscad.cq.builder import PartBuilder, node


class PlateBuilder(PartBuilder):
    catalog_type = "plate"

    def build(self, params=None) -> Part:
        part = Part("plate")
        body = cq.Workplane("XY").box(100, 80, 5)

        @node("mount_A", snap_code="M6", behavior="receives_penetration")
        def mount_a():
            return (-40, 30, 2.5)

        @node("mount_B", snap_code="M6", behavior="receives_penetration")
        def mount_b():
            return (40, 30, 2.5)

        @node("mount_C", snap_code="M6", behavior="receives_penetration")
        def mount_c():
            return (-40, -30, 2.5)

        # mount_D: schematic port only — penetration generated at assembly time

        part.geometry = body
        part.register_nodes([mount_a(), mount_b(), mount_c()])
        part.expose(["mount_A", "mount_B", "mount_C", "mount_D"])
        self._apply_catalog_defaults(part)
        return part
