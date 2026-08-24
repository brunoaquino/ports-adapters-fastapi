from __future__ import annotations

from enrollment.application.port.inbound import EnrollCommand, EnrollmentView
from enrollment.application.port.outbound import Clock, CohortCatalog, EnrollmentRepository, IdGenerator
from enrollment.domain import DuplicateEnrollment, Enrollment, EnrollmentStatus
from enrollment.domain.exceptions import CohortNotFound


class EnrollApplicant:
    def __init__(
        self,
        enrollments: EnrollmentRepository,
        catalog: CohortCatalog,
        clock: Clock,
        ids: IdGenerator,
    ) -> None:
        self._enrollments = enrollments
        self._catalog = catalog
        self._clock = clock
        self._ids = ids

    def execute(self, command: EnrollCommand) -> EnrollmentView:
        cohort = self._catalog.get(command.cohort_id)
        if cohort is None:
            raise CohortNotFound(command.cohort_id.value)

        existing = self._enrollments.find_active(command.cohort_id, command.applicant_id)
        if existing is not None:
            raise DuplicateEnrollment(command.cohort_id.value, command.applicant_id.value)

        confirmed = self._enrollments.count_confirmed(command.cohort_id)
        status = (
            EnrollmentStatus.CONFIRMED
            if cohort.has_seat(confirmed)
            else EnrollmentStatus.WAITLISTED
        )
        enrollment = Enrollment.open(
            enrollment_id=self._ids.new_enrollment_id(),
            cohort_id=command.cohort_id,
            applicant_id=command.applicant_id,
            status=status,
            at=self._clock.now(),
        )
        self._enrollments.save(enrollment)
        return EnrollmentView.from_enrollment(enrollment)
