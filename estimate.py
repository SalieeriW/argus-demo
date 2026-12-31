"""Only recent observations count towards a fresh estimate."""

from dataclasses import dataclass
from enum import StrEnum


class Policy(StrEnum):
    FALLBACK = "fallback"
    REQUIRE_FRESH = "require-fresh"


@dataclass(frozen=True)
class Delivery:
    age_minutes: int
    duration_minutes: int


@dataclass(frozen=True)
class Estimate:
    minutes: int | None
    outcome: str


DEFAULT_MINUTES = 30
FRESH_MINUTES = 60


def estimate(history: list[Delivery], policy: Policy) -> Estimate:
    durations = [item.duration_minutes for item in history if item.age_minutes < FRESH_MINUTES]
    if durations:
        return Estimate(round(sum(durations) / len(durations)), "fresh")
    if policy == Policy.REQUIRE_FRESH:
        return Estimate(None, "insufficient_history")
    return Estimate(DEFAULT_MINUTES, "fallback")
