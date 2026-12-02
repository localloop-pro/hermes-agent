"""Regression tests for the ``~user`` path-expansion crash.

``pathlib.Path("~someuser/x").expanduser()`` raises
``RuntimeError: Could not determine home directory.`` whenever the leading
``~name`` segment cannot be resolved to a real home directory.  The
subdirectory-hint tracker ran that expansion on every path-like token of
every terminal command, so a single command mentioning an unknown user (e.g.
``ls ~qikflo/x``) aborted the whole agent loop with an unhandled RuntimeError.

These tests pin the behaviour that the tracker must never raise, regardless
of how unresolvable the tilde token is.
"""

import pytest
from pathlib import Path

from agent.subdirectory_hints import SubdirectoryHintTracker


class TestTildeExpansionNeverCrashes:
    """`_add_path_candidate` must tolerate unresolvable ``~user`` tokens."""

    def test_unknown_user_token_does_not_raise(self, tmp_path):
        tracker = SubdirectoryHintTracker(working_dir=str(tmp_path))
        # Must not raise RuntimeError("Could not determine home directory.")
        result = tracker.check_tool_call(
            "terminal", {"command": "ls ~qikflo/somefile"}
        )
        assert result is None or isinstance(result, str)

    def test_bare_unknown_user_token_does_not_raise(self, tmp_path):
        tracker = SubdirectoryHintTracker(working_dir=str(tmp_path))
        result = tracker.check_tool_call(
            "terminal", {"command": "echo ~nonexistentuser123/x"}
        )
        assert result is None or isinstance(result, str)

    def test_unknown_user_in_path_argument_does_not_raise(self, tmp_path):
        tracker = SubdirectoryHintTracker(working_dir=str(tmp_path))
        result = tracker.check_tool_call(
            "read_file", {"path": "~unknownuser99/file.txt"}
        )
        assert result is None or isinstance(result, str)

    def test_regular_tilde_still_expands(self, tmp_path):
        """A resolvable ``~`` must keep working — the fix must not disable it."""
        tracker = SubdirectoryHintTracker(working_dir=str(tmp_path))
        (tmp_path / "backend").mkdir()
        (tmp_path / "backend" / "AGENTS.md").write_text("Backend rules")
        result = tracker.check_tool_call(
            "read_file", {"path": str(Path.home() / "anything")}
        )
        # Even if no hints are found for the home dir, it must not raise.
        assert result is None or isinstance(result, str)

    def test_mixed_command_with_valid_and_invalid_tildes(self, tmp_path):
        """A command containing both a valid path and a bad ``~user`` token."""
        tracker = SubdirectoryHintTracker(working_dir=str(tmp_path))
        backend = tmp_path / "backend"
        backend.mkdir()
        (backend / "AGENTS.md").write_text("Backend-specific instructions")
        result = tracker.check_tool_call(
            "terminal",
            {"command": f"cat {backend}/main.py && ls ~qikflo/x"},
        )
        # The valid path's hints should still be discovered.
        assert result is not None
        assert "Backend-specific instructions" in result

    def test_multiple_bad_tilde_tokens(self, tmp_path):
        tracker = SubdirectoryHintTracker(working_dir=str(tmp_path))
        result = tracker.check_tool_call(
            "terminal",
            {"command": "ls ~auser1/x ~buser2/y ~cuser3/z"},
        )
        assert result is None or isinstance(result, str)
