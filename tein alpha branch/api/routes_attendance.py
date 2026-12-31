from core.calc import (
    DEFAULT_THRESHOLD,
    AttendanceTotals,
    calculate_actual_percentage,
    calculate_percentage,
    calculate_totals,
    can_bunk,
    effective_counts,
    must_attend,
)
from core.parse.attendance import parse_attendance
from core.parse.lecture_log import parse_lecture_logs
from core.parse.terms import parse_terms, select_active_term
from core.schemas.attendance import SubjectAttendance
from core.schemas.lecture_log import LectureLog
from core.schemas.session import PortalSession
from core.scrape.client import PortalClient
from core.scrape.fetch_attendance import fetch_attendance
from core.scrape.fetch_subject_attendance import fetch_subject_attendance
from core.scrape.fetch_terms import fetch_terms
from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/attendance", tags=["attendance"])


class AttendanceSummaryRequest(BaseModel):
    session: PortalSession
    threshold: float = Field(default=DEFAULT_THRESHOLD, gt=0.0, le=100.0)
    include_leaves: bool = True
    unfreezed_present: int = Field(default=0, ge=0)
    unfreezed_total: int = Field(default=0, ge=0)


class AttendanceSummaryResponse(BaseModel):
    subjects: list[SubjectAttendance]
    totals: AttendanceTotals
    actual_percentage: float
    effective_attended: int
    effective_held: int
    effective_percentage: float
    can_bunk: int
    must_attend: int


class SubjectLogsRequest(BaseModel):
    session: PortalSession
    enco_subjectwise_student_id: str


@router.post("/summary", response_model=AttendanceSummaryResponse)
async def attendance_summary(
    payload: AttendanceSummaryRequest,
) -> AttendanceSummaryResponse:
    with PortalClient(payload.session) as client:
        term = select_active_term(parse_terms(fetch_terms(client)))
        raw_subjects = fetch_attendance(
            client,
            capacity=term.capacity,
            batch_ids=term.batch_ids,
            student_ids=term.student_ids,
        )

    subjects = parse_attendance(raw_subjects)
    totals = calculate_totals(subjects)
    eff_att, eff_held = effective_counts(
        totals.attended,
        totals.held,
        approved_leaves=totals.approved_leaves,
        include_leaves=payload.include_leaves,
        unfreezed_present=payload.unfreezed_present,
        unfreezed_total=payload.unfreezed_total,
    )
    return AttendanceSummaryResponse(
        subjects=subjects,
        totals=totals,
        actual_percentage=calculate_actual_percentage(
            totals.attended, totals.held, totals.approved_leaves
        ),
        effective_attended=eff_att,
        effective_held=eff_held,
        effective_percentage=calculate_percentage(eff_att, eff_held),
        can_bunk=can_bunk(eff_att, eff_held, payload.threshold),
        must_attend=must_attend(eff_att, eff_held, payload.threshold),
    )


@router.post("/subject", response_model=list[LectureLog])
async def attendance_subject_logs(payload: SubjectLogsRequest) -> list[LectureLog]:
    with PortalClient(payload.session) as client:
        raw_logs = fetch_subject_attendance(
            client,
            enco_subjectwise_student_id=payload.enco_subjectwise_student_id,
        )
    return parse_lecture_logs(raw_logs)
