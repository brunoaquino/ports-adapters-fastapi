from __future__ import annotations

from dataclasses import dataclass

from enrollment.domain.ids import CohortId


@dataclass(frozen=True, slots=True)
class Cohort:
    id: CohortId
    capacity: int

    def __post_init__(self) -> None:
        if self.capacity < 1:
            raise ValueError("cohort capacity must be at least 1")

    def has_seat(self, confirmed_count: int) -> bool:
        if confirmed_count < 0:
            raise ValueError("confirmed count cannot be negative")
        return confirmed_count < self.capacity
