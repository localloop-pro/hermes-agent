"""Tests for the shared ``safe_expanduser`` helper and its second call site.

``Path.expanduser()`` raises ``RuntimeError`` (not ``OSError``) for an
unresolvable ``~user`` prefix, which escaped the usual ``except (OSError,
ValueError)`` guards and aborted the whole agent loop.  ``safe_expanduser``
degrades gracefully instead.
"""

import os
from pathlib import Path

import pytest

from agent.tool_dispatch_helpers import _extract_parallel_scope_path
from utils import safe_expanduser


class TestSafeExpanduser:
    def test_plain_relative_path_unchanged(self):
        assert safe_expanduser("relative/path.txt") == Path("relative/path.txt")

    def test_absolute_path_unchanged(self):
        assert safe_expanduser("/tmp/x.txt") == Path("/tmp/x.txt")

    def test_tilde_expands_to_home(self):
        assert safe_expanduser("~/x.txt") == Path(os.path.expanduser("~/x.txt"))

    def test_unknown_user_does_not_raise(self):
        result = safe_expanduser("~definitely_not_a_user_xyz/x")
        assert isinstance(result, Path)
        assert "definitely_not_a_user_xyz" in str(result)

    def test_bare_unknown_user_does_not_raise(self):
        result = safe_expanduser("~definitely_not_a_user_xyz")
        assert isinstance(result, Path)

    def test_path_object_input(self):
        assert safe_expanduser(Path("/tmp/y.txt")) == Path("/tmp/y.txt")


class TestExtractParallelScopePathTilde:
    """The parallel-dispatch path guard must survive ``~user`` tokens."""

    def test_unknown_user_path_does_not_raise(self):
        result = _extract_parallel_scope_path(
            "read_file", {"path": "~definitely_not_a_user_xyz/x"}
        )
        assert isinstance(result, Path)

    def test_absolute_path_still_absolute(self):
        result = _extract_parallel_scope_path("read_file", {"path": "/tmp/a.txt"})
        assert result == Path("/tmp/a.txt")

    def test_relative_path_still_resolved(self):
        result = _extract_parallel_scope_path("read_file", {"path": "a.txt"})
        assert result is not None
        assert result.is_absolute()
