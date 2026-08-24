from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from enrollment.application import EnrollApplicant, GetEnrollment, WithdrawEnrollment
from enrollment.application.port.inbound import EnrollCommand, EnrollmentView
from enrollment.domain import (
    CohortNotFound,
    DomainError,
    DuplicateEnrollment,
    EnrollmentNotFound,
    InvalidEnrollmentState,
)
from enrollment.domain.ids import ApplicantId, CohortId, EnrollmentId


class EnrollRequest(BaseModel):
    cohort_id: str = Field(min_length=1)
    applicant_id: str = Field(min_length=1)


class EnrollmentResponse(BaseModel):
    enrollment_id: str
    cohort_id: str
    applicant_id: str
    status: str
    enrolled_at: datetime
    withdrawn_at: datetime | None

    @classmethod
    def from_view(cls, view: EnrollmentView) -> EnrollmentResponse:
        return cls(
            enrollment_id=view.enrollment_id,
            cohort_id=view.cohort_id,
            applicant_id=view.applicant_id,
            status=view.status.value,
            enrolled_at=view.enrolled_at,
            withdrawn_at=view.withdrawn_at,
        )


def create_http_app(
    *,
    enroll: EnrollApplicant,
    withdraw: WithdrawEnrollment,
    get_enrollment: GetEnrollment,
) -> FastAPI:
    app = FastAPI(
        title="ports-adapters-fastapi",
        version="0.1.0",
        summary="Cohort enrollment behind ports. FastAPI stays at the edge.",
    )
    router = APIRouter()

    @router.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @router.post("/v1/enrollments", status_code=201)
    def enroll_applicant(body: EnrollRequest) -> EnrollmentResponse:
        view = enroll.execute(
            EnrollCommand(
                cohort_id=CohortId(body.cohort_id),
                applicant_id=ApplicantId(body.applicant_id),
            )
        )
        return EnrollmentResponse.from_view(view)

    @router.get("/v1/enrollments/{enrollment_id}")
    def read_enrollment(enrollment_id: str) -> EnrollmentResponse:
        view = get_enrollment.execute(EnrollmentId(enrollment_id))
        return EnrollmentResponse.from_view(view)

    @router.post("/v1/enrollments/{enrollment_id}/withdraw")
    def withdraw_enrollment(enrollment_id: str) -> EnrollmentResponse:
        view = withdraw.execute(EnrollmentId(enrollment_id))
        return EnrollmentResponse.from_view(view)

    app.include_router(router)

    @app.exception_handler(EnrollmentNotFound)
    @app.exception_handler(CohortNotFound)
    def not_found(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"error": str(exc)})

    @app.exception_handler(DuplicateEnrollment)
    @app.exception_handler(InvalidEnrollmentState)
    def conflict(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"error": str(exc)})

    return app
