# Schematic Scripting Computer Aided Design (SSCAD)

PlantUML schematics are the source of truth for parametric CadQuery assemblies. Define components, ports, and nets in readable `.puml` files; compile to 3D geometry with snapping, penetration, routing, and simulation hooks.

## Quick start

```bash
pip install -e .
make validate
make assemble
make test
```

## CLI

```bash
sscad validate examples/motor_pump.puml
sscad erc examples/plate_screws.puml --build
sscad assemble examples/motor_pump.puml --show-ports
sscad snap examples/plate_screws.puml
sscad route examples/piping_tee.puml
sscad sim examples/motor_pump.puml --t 0.5
sscad view examples/motor_pump.puml --build
```

## Project layout

```
schematic.puml      # PlantUML source of truth
catalog/            # Part type definitions (YAML, inheritance)
parts/              # CadQuery builders with @node declarations
examples/           # Example schematics
sscad.toml          # Project manifest
build/              # Generated STEP output
```

## Python API

```python
from sscad import compile, parse

graph = parse("examples/motor_pump.puml")
assembly = compile("examples/motor_pump.puml")
```

## Architecture

1. **Phase 1** — PlantUML parser → `SchematicGraph`, catalog, validator
2. **Phase 2** — CadQuery builders, ERC (schematic ↔ geometry), assembler
3. **Phase 3** — Snap compatibility, KiCad-style nets, auto-router
4. **Phase 4** — Kinematic simulator, visualizer, codable animations

See `schema/sscad-meta-v1.schema.json` for metadata format.
