import sys

from examples.terminal_menu import launch
from motif.interfaces.terminal import menu


def test_menu_keeps_the_common_choices_first(monkeypatch, capsys):
    choices = iter(["3", "2", "1", "q", "1", "q"])
    monkeypatch.setattr("builtins.input", lambda _: next(choices))
    called = []
    menu(
        "Example",
        open_app=lambda: called.append("open"),
        development=[("Checkout status", lambda: called.append("checkout"))],
        additional=[("Browse", lambda: called.append("browse"))],
    )
    assert called == ["browse", "checkout", "open"]
    rendered = capsys.readouterr().out
    assert "1  Open\n2  Development tools\n3  Browse" in rendered
    assert "Development tools\n1  Checkout status\nq  Back" in rendered


def test_example_preserves_explicit_and_noninteractive_argv(monkeypatch, tmp_path):
    called = []

    def cli(argv):
        called.append(argv)
        return 2

    def open_app():
        raise AssertionError("The menu should not launch the application")

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    explicit = ["serve", "--port", "8771"]
    kwargs = dict(title="Example", checkout=tmp_path, cli=cli, open_app=open_app)
    assert launch(explicit, **kwargs) == 2
    monkeypatch.setattr(sys.stdout, "isatty", lambda: False)
    assert launch([], **kwargs) == 2
    assert called == [explicit, []]
