"""Thin wrapper to train ONLY the Deontic head with sensible defaults.

Equivalent to:
  python train.py --target deon --fuzzy <...> --epochs 10 --batch-size 16 --max-len 192

Usage:
  python token_classifier/train_deon.py                       # literal_only (default)
  python token_classifier/train_deon.py --fuzzy literal_plus_fuzzy
  python token_classifier/train_deon.py --epochs 5            # override anything
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import train  # noqa: E402

DEFAULT_ARGV = [
    "--target", "deon",
    "--fuzzy", "literal_only",
    "--epochs", "10",
    "--batch-size", "16",
    "--max-len", "192",
    "--lr", "3e-5",
]


def main():
    user_argv = sys.argv[1:]
    # Users' values win: for every default flag, only inject it if the user
    # didn't already pass it.
    merged = list(user_argv)
    i = 0
    while i < len(DEFAULT_ARGV):
        flag = DEFAULT_ARGV[i]
        value = DEFAULT_ARGV[i + 1]
        if flag not in merged:
            merged += [flag, value]
        i += 2
    sys.argv = [sys.argv[0]] + merged
    train.main()


if __name__ == "__main__":
    main()
