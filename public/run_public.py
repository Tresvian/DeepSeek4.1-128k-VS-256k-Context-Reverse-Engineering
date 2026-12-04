from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from net_client import execute  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    parser.add_argument("--scenario", type=Path, default=Path(__file__).with_name("scenario.json"))
    args = parser.parse_args()
    operations = json.loads(args.scenario.read_text(encoding="utf-8"))
    print(json.dumps(execute(args.executable, operations), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
