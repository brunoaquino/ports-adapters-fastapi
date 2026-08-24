from __future__ import annotations

from fastapi import FastAPI

from enrollment.adapter.inbound.http import create_http_app
from enrollment.adapter.outbound.memory import InMemoryCohortCatalog, InMemoryEnrollmentRepository
from enrollment.adapter.outbound.system import SystemClock, UuidGenerator
from enrollment.application import EnrollApplicant, GetEnrollment, WithdrawEnrollment
from enrollment.application.port.outbound import Clock, CohortCatalog, EnrollmentRepository, IdGenerator
from enrollment.domain import Cohort
from enrollment.domain.ids import CohortId

DEFAULT_COHORTS = (
    Cohort(id=CohortId("cohort-python-101"), capacity=2),
    Cohort(id=CohortId("cohort-sre-lab"), capacity=1),
)


def create_app(
    *,
    enrollments: EnrollmentRepository | None = None,
    catalog: CohortCatalog | None = None,
    clock: Clock | None = None,
    ids: IdGenerator | None = None,
) -> FastAPI:
    """Composition root. Routes do not construct the graph."""
    store = enrollments or InMemoryEnrollmentRepository()
    cohorts = catalog or InMemoryCohortCatalog(list(DEFAULT_COHORTS))
    time_source = clock or SystemClock()
    id_source = ids or UuidGenerator()
    return create_http_app(
        enroll=EnrollApplicant(store, cohorts, time_source, id_source),
        withdraw=WithdrawEnrollment(store, time_source),
        get_enrollment=GetEnrollment(store),
    )
