"""Estimate delivery time in whole minutes."""

from dataclasses import dataclass

DEFAULT_MINUTES = 30


@dataclass(frozen=True)
class Delivery:
    age_minutes: int
    duration_minutes: int


def estimate_minutes(history: list[Delivery]) -> int:
    if not history:
        return DEFAULT_MINUTES
    return round(sum(item.duration_minutes for item in history) / len(history))
