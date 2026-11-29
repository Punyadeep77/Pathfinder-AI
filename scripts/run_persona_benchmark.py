"""Run the reviewable synthetic persona benchmark from the project root."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.research.benchmark import BENCHMARK_PATH, evaluate_all_configurations


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Pathfinder decision configurations.")
    parser.add_argument("--benchmark", type=Path, default=BENCHMARK_PATH)
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    logging.getLogger("src.database.connection").setLevel(logging.WARNING)
    print(json.dumps(evaluate_all_configurations(args.benchmark, args.k), indent=2))


if __name__ == "__main__":
    main()
