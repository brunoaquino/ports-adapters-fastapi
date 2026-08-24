from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from enrollment.domain.ids import EnrollmentId


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class UuidGenerator:
    def new_enrollment_id(self) -> EnrollmentId:
        return EnrollmentId(str(uuid4()))
