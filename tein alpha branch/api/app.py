from api.routes_attendance import router as attendance_router
from api.routes_auth import router as auth_router
from api.routes_schedule import router as schedule_router
from core.schemas.errors import BadCredentials, ParseError, PortalDown, SessionExpired
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="TEIN API", version="0.1.0")
app.include_router(auth_router)
app.include_router(attendance_router)
app.include_router(schedule_router)


@app.exception_handler(BadCredentials)
async def handle_bad_credentials(_: Request, exc: BadCredentials) -> JSONResponse:
    return JSONResponse(status_code=401, content={"detail": str(exc)})


@app.exception_handler(SessionExpired)
async def handle_session_expired(_: Request, exc: SessionExpired) -> JSONResponse:
    return JSONResponse(status_code=401, content={"detail": str(exc)})


@app.exception_handler(PortalDown)
async def handle_portal_down(_: Request, exc: PortalDown) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.exception_handler(ParseError)
async def handle_parse_error(_: Request, exc: ParseError) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": str(exc)})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
