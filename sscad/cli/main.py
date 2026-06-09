from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sscad.assemble.assembler import Assembler, assemble_schematic
from sscad.catalog.loader import CatalogRegistry
from sscad.erc.checker import erc_build, erc_schematic
from sscad.ir.compiler import compile_graph
from sscad.nets.model import build_nets_from_spec, run_net_drc
from sscad.project import default_catalog, load_project
from sscad.route.autoroute import auto_route_assembly
from sscad.schematic.parser import parse_schematic
from sscad.schematic.validate import validate_schematic
from sscad.sim.kinematics import build_kinematic_tree, simulate_step
from sscad.snap.compatibility import check_snap_pair
from sscad.viz.preview import view_report


def _load(schematic: Path):
    from sscad.project import find_project_root

    catalog, project = default_catalog(find_project_root(schematic.parent))
    graph = parse_schematic(schematic)
    return graph, catalog, project


def cmd_validate(args):
    graph, catalog, _ = _load(Path(args.schematic))
    report = validate_schematic(graph, catalog)
    for issue in report.issues:
        print(f"[{issue.level}] {issue.message}")
    return 0 if report.ok else 1


def cmd_erc(args):
    graph, catalog, project = _load(Path(args.schematic))
    if args.build:
        assembly = assemble_schematic(graph, catalog, project.root)
        report = erc_build(graph, catalog, assembly)
    else:
        report = erc_schematic(graph, catalog)
    for issue in report.issues:
        loc = f" ({issue.component}.{issue.port})" if issue.component else ""
        print(f"[{issue.level}] {issue.message}{loc}")
    return 0 if report.ok else 1


def cmd_assemble(args):
    graph, catalog, project = _load(Path(args.schematic))
    assembly = assemble_schematic(graph, catalog, project.root, dry_run=args.dry_run)
    for line in assembly.placement_log:
        print(line)
    if args.dry_run:
        print(f"Dry run: {len(assembly.spec.connections)} connections resolved")
        return 0
    out = project.build_dir / "assembly.step"
    Assembler(catalog, project.root).export_step(assembly, out)
    print(f"Exported: {out}")
    if args.show_ports:
        debug = project.build_dir / "debug_ports.step"
        Assembler(catalog, project.root).export_debug_ports(assembly, debug)
        print(f"Debug ports: {debug}")
    return 0


def cmd_snap(args):
    graph, catalog, project = _load(Path(args.schematic))
    spec = compile_graph(graph, catalog)
    assembly = assemble_schematic(graph, catalog, project.root)
    for conn in spec.connections:
        try:
            src = assembly.parts[conn.from_alias].part.get_node(conn.from_port)
            tgt = assembly.parts[conn.to_alias].part.get_node(conn.to_port)
            report = check_snap_pair(src, tgt)
            for issue in report.issues:
                print(f"[{issue.level}] {conn.id}: {issue.message}")
        except KeyError as e:
            print(f"[error] {conn.id}: missing node {e}")
            return 1
    print("Snap check complete")
    return 0


def cmd_route(args):
    graph, catalog, project = _load(Path(args.schematic))
    spec = compile_graph(graph, catalog)
    assembly = assemble_schematic(graph, catalog, project.root)
    nets: dict = {}
    for conn in spec.connections:
        if conn.net:
            nets.setdefault(conn.net, []).append((conn.from_alias, conn.from_port))
            nets.setdefault(conn.net, []).append((conn.to_alias, conn.to_port))
    plans = auto_route_assembly(assembly, nets)
    for net_name, plan in plans.items():
        print(f"Net {net_name}: {len(plan.segments)} segments, {len(plan.elbows)} elbows")
    return 0


def cmd_sim(args):
    graph, catalog, project = _load(Path(args.schematic))
    tree = build_kinematic_tree(graph)
    assembly = assemble_schematic(graph, catalog, project.root)
    posed = simulate_step(assembly, tree, args.t)
    out = project.build_dir / f"posed_t{args.t}.step"
    Assembler(catalog, project.root).export_step(posed, out)
    print(f"Joints: {len(tree.joints)}, exported {out}")
    return 0


def cmd_view(args):
    graph, catalog, project = _load(Path(args.schematic))
    assembly = None
    if args.build:
        assembly = assemble_schematic(graph, catalog, project.root)
    print(view_report(Path(args.schematic), assembly))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="sscad", description="Schematic Scripting CAD")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate schematic")
    p_val.add_argument("schematic")
    p_val.set_defaults(func=cmd_validate)

    p_erc = sub.add_parser("erc", help="Electrical/rules check")
    p_erc.add_argument("schematic")
    p_erc.add_argument("--build", action="store_true")
    p_erc.set_defaults(func=cmd_erc)

    p_asm = sub.add_parser("assemble", help="Build assembly")
    p_asm.add_argument("schematic")
    p_asm.add_argument("--dry-run", action="store_true")
    p_asm.add_argument("--show-ports", action="store_true")
    p_asm.set_defaults(func=cmd_assemble)

    p_snap = sub.add_parser("snap", help="Check snap compatibility")
    p_snap.add_argument("schematic")
    p_snap.set_defaults(func=cmd_snap)

    p_route = sub.add_parser("route", help="Auto-route nets")
    p_route.add_argument("schematic")
    p_route.set_defaults(func=cmd_route)

    p_sim = sub.add_parser("sim", help="Kinematic simulation pose")
    p_sim.add_argument("schematic")
    p_sim.add_argument("--t", type=float, default=0.25)
    p_sim.set_defaults(func=cmd_sim)

    p_view = sub.add_parser("view", help="View schematic/assembly info")
    p_view.add_argument("schematic")
    p_view.add_argument("--build", action="store_true")
    p_view.set_defaults(func=cmd_view)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
