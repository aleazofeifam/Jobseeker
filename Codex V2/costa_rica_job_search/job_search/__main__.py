from __future__ import annotations

import sys

from .cli import main


def normalize_dashes(arguments: list[str]) -> list[str]:
    # Accept commands copied from rich-text documents using en/em dashes.
    return [argument.replace("—", "--", 1).replace("–", "--", 1) if argument.startswith(("—", "–")) else argument for argument in arguments]


if __name__ == "__main__":
    raise SystemExit(main(normalize_dashes(sys.argv[1:])))
