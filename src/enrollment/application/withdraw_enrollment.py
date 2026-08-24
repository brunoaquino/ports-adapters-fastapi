from __future__ import annotations

from enrollment.application.port.inbound import EnrollmentView
from enrollment.application.port.outbound import Clock, EnrollmentRepository
from enrollment.domain import EnrollmentNotFound, EnrollmentStatus
from enrollment.domain.ids import EnrollmentId


class WithdrawEnrollment:
    def __init__(self, enrollments: EnrollmentRepository, clock: Clock) -> None:
        self._enrollments = enrollments
        self._clock = clock

    def execute(self, enrollment_id: EnrollmentId) -> EnrollmentView:
        enrollment = self._enrollments.get(enrollment_id)
        if enrollment is None:
            raise EnrollmentNotFound(enrollment_id.value)

        freed_a_seat = enrollment.status is EnrollmentStatus.CONFIRMED
        enrollment.withdraw(self._clock.now())
        self._enrollments.save(enrollment)

        if freed_a_seat:
            next_up = self._enrollments.next_waitlisted(enrollment.cohort_id)
            if next_up is not None:
                next_up.confirm_from_waitlist()
                self._enrollments.save(next_up)

        return EnrollmentView.from_enrollment(enrollment)
