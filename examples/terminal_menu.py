"""Add an interactive bare invocation to an application's existing CLI."""

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from motif.development import checkout_status
from motif.interfaces.terminal import Choice, menu


def launch(
    arguments: list[str],
    *,
    title: str,
    checkout: Path,
    cli: Callable[[list[str]], int | None],
    open_app: Callable[[], None],
    additional: Sequence[Choice] = (),
) -> int:
    if arguments or not (sys.stdin.isatty() and sys.stdout.isatty()):
        return cli(arguments) or 0

    def show_checkout() -> None:
        revision, clean = checkout_status(checkout)
        print(f"{checkout}: {revision} ({'clean' if clean else 'modified'})")

    menu(
        title,
        open_app=open_app,
        development=[("Checkout revision and status", show_checkout)],
        additional=additional,
    )
    return 0


def main(arguments: list[str]) -> int:
    def cli(argv: list[str]) -> int:
        parser = argparse.ArgumentParser(prog="terminal-menu-example")
        parser.add_argument("--version", action="version", version="terminal-menu example")
        parser.parse_args(argv)
        parser.print_help()
        return 0

    def open_app() -> None:
        print("The application supplies its own Open operation.")

    return launch(
        arguments, title="Terminal menu example", checkout=Path.cwd(),
        cli=cli, open_app=open_app,
    )


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
