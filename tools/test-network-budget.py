from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "public"))
sys.path.insert(0, str(ROOT / "scratch"))

import net_client  # noqa: E402
import probe  # noqa: E402


def main() -> None:
    probe._connection_count = probe.MAX_CONNECTIONS
    try:
        probe._reserve_connection()
    except RuntimeError:
        pass
    else:
        raise AssertionError("probe connection limit was not enforced")

    try:
        net_client.execute(Path("unused.exe"), [{}] * (net_client.MAX_OPERATIONS + 1))
    except ValueError:
        pass
    else:
        raise AssertionError("public operation limit was not enforced before launch")


if __name__ == "__main__":
    main()
