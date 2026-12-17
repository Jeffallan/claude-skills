"""Errors the guard commands report to the user."""

from __future__ import annotations


class GuardError(Exception):
    """A refusal: the command ran but its precondition failed (exit 1)."""


class CorruptGuardFile(GuardError):
    """A guard state file exists but cannot be read as its expected format."""


class NotARepo(GuardError):
    """The working directory is not inside a git repository (exit 2)."""


class BadInput(GuardError):
    """A command's input folder or file is missing or unreadable (exit 2)."""
