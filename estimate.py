"""Estimate delivery time in whole minutes."""

from dataclasses import dataclass

DEFAULT_MINUTES = 30
WINDOW_MINUTES = 60


@dataclass(frozen=True)
class Delivery:
    age_minutes: int
    duration_minutes: int


def estimate_minutes(history: list[Delivery]) -> int:
    if not history:
        return DEFAULT_MINUTES
    recent = [item for item in history if item.age_minutes < WINDOW_MINUTES]
    if not recent:
        return DEFAULT_MINUTES
    return round(sum(item.duration_minutes for item in recent) / len(recent))
