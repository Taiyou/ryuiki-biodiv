"""CLI: uv run python -m bio_rules validate <bundle> [--registry ...] [--upstream ...] [--sensitive ...]"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bio_rules.validate import validate_bundle


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bio-rules")
    sub = parser.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate", help="validate one or more draft bundles")
    v.add_argument("bundles", nargs="+", type=Path)
    v.add_argument("--registry", type=Path, required=True, help="sources/sources.yaml")
    v.add_argument("--upstream", type=Path, help="upstream.json (checks watershed_id_version)")
    v.add_argument("--sensitive", type=Path, help="sensitive-species CSV (taxonKey / scientificName)")
    args = parser.parse_args(argv)

    reports = [validate_bundle(b, args.registry, args.upstream, args.sensitive) for b in args.bundles]
    json.dump([r.to_dict() for r in reports], sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if all(r.ok for r in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
