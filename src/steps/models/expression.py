"""Musical expression profiles separated from core timeline events (R01)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Sequence

from .timeline import TimelineEvent


@dataclass(frozen=True)
class ExpressionProfile:
    name: str
    articulation: str
    duration_ratio_num: int
    duration_ratio_den: int
    base_velocity: int
    accent_velocity: int
    accent_every_n: int = 4

    def __post_init__(self) -> None:
        if self.duration_ratio_num <= 0 or self.duration_ratio_den <= 0:
            raise ValueError("Duration ratio must be positive.")
        if not (1 <= self.base_velocity <= 127 and 1 <= self.accent_velocity <= 127):
            raise ValueError("MIDI velocities must be in 1..127.")
        if self.accent_every_n < 1:
            raise ValueError("accent_every_n must be >= 1.")


EXPRESSION_PRESETS: dict[str, ExpressionProfile] = {
    "legato": ExpressionProfile("legato", "LEGATO", 1, 1, 78, 92, 4),
    "staccato": ExpressionProfile("staccato", "STACCATO", 1, 2, 72, 96, 4),
    "tenuto": ExpressionProfile("tenuto", "TENUTO", 9, 10, 84, 96, 4),
    "accented": ExpressionProfile("accented", "ACCENTED", 4, 5, 70, 112, 2),
}


@dataclass(frozen=True)
class ExpressedEvent:
    original: TimelineEvent
    interpreted: TimelineEvent
    articulation: str
    velocity: int


def apply_expression_profile(
    events: Sequence[TimelineEvent],
    profile: ExpressionProfile | str,
) -> tuple[ExpressedEvent, ...]:
    """Apply an expression profile without mutating or losing the original timeline events."""
    prof = EXPRESSION_PRESETS[profile] if isinstance(profile, str) else profile
    ordered = sorted(events, key=lambda e: e.start_tick)
    out: list[ExpressedEvent] = []
    for idx, ev in enumerate(ordered):
        scaled_dur = max(1, (ev.duration_ticks * prof.duration_ratio_num) // prof.duration_ratio_den)
        vel = prof.accent_velocity if (idx % prof.accent_every_n == 0) else prof.base_velocity
        interpreted = replace(ev, duration_ticks=scaled_dur)
        out.append(ExpressedEvent(original=ev, interpreted=interpreted, articulation=prof.articulation, velocity=vel))
    return tuple(out)


def revert_expression_profile(expressed: Sequence[ExpressedEvent]) -> tuple[TimelineEvent, ...]:
    """Restore the exact original timeline events from an expression interpretation."""
    return tuple(item.original for item in expressed)
