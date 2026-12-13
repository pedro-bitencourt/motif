"""`python -m motif`: the command line, in interfaces/cli.py."""
import sys

from .interfaces.cli import main

sys.exit(main(sys.argv[1:]))
