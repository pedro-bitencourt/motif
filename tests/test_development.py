import subprocess

from motif.development import checkout_status


def test_checkout_status_includes_untracked_and_tracked_changes(tmp_path):
    def git(*arguments):
        return subprocess.check_output(
            ["git", *arguments], cwd=tmp_path, stderr=subprocess.PIPE, text=True,
        ).strip()

    git("init")
    tracked = tmp_path / "tracked.txt"
    tracked.write_text("original")
    git("add", tracked.name)
    git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "Initial")
    revision = git("rev-parse", "HEAD")
    index = tmp_path / ".git" / "index"
    original_index = index.read_bytes(), index.stat().st_mtime_ns

    assert checkout_status(tmp_path) == (revision, True)
    extra = tmp_path / "untracked.txt"
    extra.write_text("new")
    git("config", "status.showUntrackedFiles", "no")
    assert checkout_status(tmp_path) == (revision, False)
    extra.unlink()
    tracked.write_text("changed contents")
    assert checkout_status(tmp_path) == (revision, False)
    assert (index.read_bytes(), index.stat().st_mtime_ns) == original_index
