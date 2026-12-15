"""A numbered terminal menu for an application's own operations."""

from collections.abc import Callable, Sequence

Choice = tuple[str, Callable[[], None]]


def _choose(title: str, choices: Sequence[Choice], exit_label: str) -> bool:
    print(f"\n{title}")
    for number, (label, _) in enumerate(choices, start=1):
        print(f"{number}  {label}")
    print(f"q  {exit_label}")
    try:
        selected = input("> ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    if selected in {"", "q", "quit"}:
        return False
    for number, (_, operation) in enumerate(choices, start=1):
        if selected == str(number):
            operation()
            return True
    print(f"Unknown choice {selected!r}")
    return True


def menu(
    title: str,
    *,
    open_app: Callable[[], None],
    development: Sequence[Choice],
    additional: Sequence[Choice] = (),
) -> None:
    """Present Open, Development tools, and the application's supplied choices."""

    def develop() -> None:
        while _choose("Development tools", development, "Back"):
            pass

    choices = [("Open", open_app), ("Development tools", develop), *additional]
    while _choose(title, choices, "Quit"):
        pass
