from typing import Annotated

from fastapi import Depends

from app.db import SessionDep
from app.services import utcnow
from app.services.auth import AuthService
from app.services.events import EventService
from app.services.registrations import RegistrationService
from app.uow import UnitOfWork


def get_uow(session: SessionDep) -> UnitOfWork:
    return UnitOfWork(session)


UowDep = Annotated[UnitOfWork, Depends(get_uow)]


def get_event_service(uow: UowDep) -> EventService:
    return EventService(uow, now=utcnow)


def get_registration_service(uow: UowDep) -> RegistrationService:
    return RegistrationService(uow, now=utcnow)


def get_auth_service(uow: UowDep) -> AuthService:
    return AuthService(uow)


EventServiceDep = Annotated[EventService, Depends(get_event_service)]
RegistrationServiceDep = Annotated[RegistrationService, Depends(get_registration_service)]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
