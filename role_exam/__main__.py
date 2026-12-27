from argparse import ArgumentParser
import sys
from pathlib import Path
from .dataset import DEFAULT_DATASET
from .run import run, save, controls_pass, markdown


def main():
    parser = ArgumentParser(description="Run deterministic synthetic role-exam controls")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET, help="exact locked fixture copy (synthetic data only)")
    parser.add_argument("--output", type=Path, help="optional local directory for JSON and Markdown reports")
    args = parser.parse_args()
    try:
        report = run(args.dataset)
    except (ValueError, OSError) as exc:
        print(f"INVALID exam: {exc}", file=sys.stderr)
        return 2
    if args.output:
        save(report, args.output)
    print(markdown(report))
    return 0 if controls_pass(report) else 1


if __name__ == "__main__":
    raise SystemExit(main())
