"""Access to individually reviewed learning examples for the desktop app."""

from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Literal

from src.steps.progression.engine import ReviewedProgression
from src.steps.progression.reviewed import PublicationError, load_reviewed_catalog
from src.steps.theory.chord import parse_chord
from src.steps.theory.pitch import parse_spelling

__all__ = ["get_reviewed_progression", "list_reviewed_progressions", "matching_reviewed_progressions"]

REGISTRY = Path(__file__).resolve().parents[1] / "knowledge/sources/registry.yaml"


def list_reviewed_progressions() -> tuple[ReviewedProgression, ...]:
    """Load the app's pilot examples using its product source register."""
    return load_reviewed_catalog(registry_path=REGISTRY)


def get_reviewed_progression(prog_id: str) -> ReviewedProgression:
    """Return a published pilot example by its identifier."""
    for example in list_reviewed_progressions():
        if example.progression.prog_id == prog_id:
            return example
    raise PublicationError(f"Progression {prog_id!r} is outside the reviewed pilot.")


def matching_reviewed_progressions(
    examples: Iterable[ReviewedProgression],
    tonic: str,
    is_minor: bool,
    chords: Sequence[str],
    convention: Literal["INT", "DE"],
) -> tuple[ReviewedProgression, ...]:
    """Find published examples with the same written key, mode and chord sequence."""
    if not chords:
        return ()
    root = parse_spelling(tonic, convention)
    progression = [parse_chord(symbol, convention) for symbol in chords]
    return tuple(
        example for example in examples
        if example.progression.default_key.endswith("m") == is_minor
        and parse_spelling(example.progression.default_key.removesuffix("m"), "INT") == root
        and example.progression.chord_definitions == progression
    )
