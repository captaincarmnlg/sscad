.PHONY: test install validate example assemble erc

test:
	python -m unittest discover -v

install:
	pip install -e .

validate:
	python -m sscad.cli.main validate examples/motor_pump.puml
	python -m sscad.cli.main validate examples/piping_tee.puml
	python -m sscad.cli.main validate examples/plate_screws.puml

erc:
	python -m sscad.cli.main erc examples/plate_screws.puml --build

assemble:
	python -m sscad.cli.main assemble examples/motor_pump.puml --show-ports

example: assemble
