"""Canonical key-selection data shared by every key picker (E11-B1).

The desktop previously kept three copies of the tonic list. This module is the
single Tk-free source for selectable tonics per notation convention and for
the distinction between the project key and a key that is only being explored.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .pitch import parse_spelling

TONIC_OPTIONS_INT: tuple[str, ...] = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
TONIC_OPTIONS_DE: tuple[str, ...] = ("C", "Cis", "D", "Es", "E", "F", "Fis", "G", "As", "A", "B", "H")


def tonic_options(convention: Literal["INT", "DE"], current: str | None = None) -> tuple[str, ...]:
    """Return the selectable tonics; a valid current spelling outside the list is appended."""
    options = TONIC_OPTIONS_DE if convention == "DE" else TONIC_OPTIONS_INT
    if current is None or current in options:
        return options
    parse_spelling(current, convention=convention)
    return (*options, current)


@dataclass(frozen=True)
class KeySelection:
    """A tonic and major/minor mode, as shown by a key picker."""

    tonic: str
    minor: bool

    def differs_from(self, tonic: str, minor: bool) -> bool:
        """True when applying this selection would change the given project key."""
        return (self.tonic, self.minor) != (tonic, minor)
