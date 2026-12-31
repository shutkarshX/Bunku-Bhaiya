from datetime import date

from core.parse.schedule import parse_schedule
from core.parse.terms import parse_terms, select_active_term
from core.parse.today_schedule import parse_today_schedule
from core.schemas.schedule import ScheduleSlot
from core.schemas.session import PortalSession
from core.schemas.today_schedule import TodayScheduleSlot
from core.scrape.client import PortalClient
from core.scrape.fetch_schedule import fetch_schedule
from core.scrape.fetch_terms import fetch_terms
from core.scrape.fetch_today_schedule import fetch_today_schedule
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/schedule", tags=["schedule"])


class TodayScheduleRequest(BaseModel):
    session: PortalSession
    target_date: date | None = None


class RangeScheduleRequest(BaseModel):
    session: PortalSession
    start_date: date
    end_date: date


@router.post("/today", response_model=list[TodayScheduleSlot])
async def schedule_today(payload: TodayScheduleRequest) -> list[TodayScheduleSlot]:
    with PortalClient(payload.session) as client:
        raw_slots = fetch_today_schedule(client, target_date=payload.target_date)
    return parse_today_schedule(raw_slots)


@router.post("/range", response_model=list[ScheduleSlot])
async def schedule_range(payload: RangeScheduleRequest) -> list[ScheduleSlot]:
    with PortalClient(payload.session) as client:
        term = select_active_term(parse_terms(fetch_terms(client)))
        raw_slots = fetch_schedule(
            client,
            start_date=payload.start_date,
            end_date=payload.end_date,
            term_id=str(term.semester_id),
            student_ids=term.student_ids,
        )
    return parse_schedule(raw_slots)
