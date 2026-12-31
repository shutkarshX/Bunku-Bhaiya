from typing import Literal

from core.schemas.credentials import Credentials
from core.schemas.session import PortalSession
from core.scrape.login import login
from fastapi import APIRouter
from pydantic import BaseModel, SecretStr

router = APIRouter(prefix="/auth", tags=["auth"])

StorageMode = Literal["v1", "v2", "v3"]


class LoginRequest(BaseModel):
    username: str
    password: SecretStr
    mode: StorageMode = "v2"


class LoginResponse(BaseModel):
    mode: StorageMode
    session: PortalSession


@router.post("/login", response_model=LoginResponse)
async def auth_login(payload: LoginRequest) -> LoginResponse:
    creds = Credentials(username=payload.username, password=payload.password)
    session = login(creds)
    return LoginResponse(mode=payload.mode, session=session)
