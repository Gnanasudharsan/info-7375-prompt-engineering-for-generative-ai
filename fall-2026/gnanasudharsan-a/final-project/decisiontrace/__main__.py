"""python -m decisiontrace ask | approve | apply (see decisiontrace/cli.py)."""
import sys

from .cli import main

raise SystemExit(main(sys.argv[1:]))
