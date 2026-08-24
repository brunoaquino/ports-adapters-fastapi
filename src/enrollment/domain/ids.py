from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class EnrollmentId:
    value: str

    def __post_init__(self) -> None:
        if not self.value.strip():
            raise ValueError("enrollment id is required")


@dataclass(frozen=True, slots=True)
class CohortId:
    value: str

    def __post_init__(self) -> None:
        if not self.value.strip():
            raise ValueError("cohort id is required")


@dataclass(frozen=True, slots=True)
class ApplicantId:
    value: str

    def __post_init__(self) -> None:
        if not self.value.strip():
            raise ValueError("applicant id is required")
