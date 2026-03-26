from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .cluster import ColonialSuperOrganismCluster
from .layer0 import GenesisArchitect, QASimulator
from .models import GenesisBlueprint


def _dump(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def main() -> None:
    parser = argparse.ArgumentParser(description="Colonial Super-Organism CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    layer0_parser = subparsers.add_parser("layer0", help="Generate a Layer 0 blueprint and QA report")
    layer0_parser.add_argument("--brief", required=True, help="Project brief for the Genesis architect")
    layer0_parser.add_argument("--target-specialists", type=int, default=3)
    layer0_parser.add_argument("--blueprint-out", help="Optional path for blueprint JSON")
    layer0_parser.add_argument("--qa-out", help="Optional path for QA report JSON")

    run_parser = subparsers.add_parser("run", help="Run the live 22-unit cluster")
    run_parser.add_argument("--brief", help="Project brief used to generate a blueprint on the fly")
    run_parser.add_argument("--blueprint", help="Path to a saved blueprint JSON file")
    run_parser.add_argument("--request", required=True, help="User request for the live colony")
    run_parser.add_argument("--trace", action="store_true", help="Print the full trace instead of only the final packet")

    args = parser.parse_args()

    if args.command == "layer0":
        blueprint = GenesisArchitect().generate(args.brief, target_specialists=args.target_specialists)
        qa_report = QASimulator().run(blueprint)
        if args.blueprint_out:
            Path(args.blueprint_out).write_text(blueprint.json(indent=2), encoding="utf-8")
        if args.qa_out:
            Path(args.qa_out).write_text(qa_report.json(indent=2), encoding="utf-8")
        print(_dump({"blueprint": blueprint.dict(), "qa_report": qa_report.dict()}))
        return

    if args.blueprint:
        blueprint = GenesisBlueprint.parse_file(args.blueprint)
    elif args.brief:
        blueprint = GenesisArchitect().generate(args.brief, target_specialists=3)
    else:
        raise SystemExit("Either --brief or --blueprint is required for the run command.")

    cluster = ColonialSuperOrganismCluster.from_blueprint(blueprint)
    trace = cluster.run(args.request)
    print(_dump(trace.dict() if args.trace else trace.final_packet.dict()))
