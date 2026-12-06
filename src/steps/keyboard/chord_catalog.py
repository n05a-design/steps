"""Discover the supported chord qualities without depending on the desktop."""

from dataclasses import dataclass
from typing import Literal

from ..theory.chord import CHORD_TEMPLATES, ChordDefinition
from ..theory.pitch import NoteSpelling
from .chord_tones import render_chord_symbol


@dataclass(frozen=True)
class ChordCatalogEntry:
    symbol: str
    quality: str
    family: str


def chord_catalog(
    root: NoteSpelling, convention: Literal["INT", "DE"],
) -> tuple[ChordCatalogEntry, ...]:
    """Render the canonical templates in their existing catalog order."""
    return tuple(
        ChordCatalogEntry(
            render_chord_symbol(ChordDefinition(root, quality), convention),
            quality,
            template["category"],
        )
        for quality, template in CHORD_TEMPLATES.items()
    )
