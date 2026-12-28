import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from app.live import hub
from app.logs import RequestLogMiddleware, setup_logging
from app.routers import auth, registrations, catalog, events, me, system, live
from app.admin import setup_admin
from app.settings import settings

setup_logging(settings)

TAGS = [
    {"name": "Мероприятия", "description": "Афиша: создание, просмотр, изменение и удаление."},
    {"name": "Записи", "description": "Запись студентов на мероприятия."},
    {"name": "Вход", "description": "Регистрация, вход и выход. Сессия хранится в cookie `session`."},
    {"name": "Реальное время", "description": "Потоки Server-Sent Events."},
    {"name": "Справочники", "description": "Клубы и аудитории."},
    {"name": "Служебное", "description": "Проверка, что сервис жив."},
]

@asynccontextmanager
async def lifespan(app: FastAPI):
    listener = asyncio.create_task(hub.listen())
    yield
    listener.cancel()

app = FastAPI(
    lifespan=lifespan,
    title="WEB-ОИС API",
    description="API студенческой афиши мероприятий. Бизнес-правила BR-1…BR-10 — в docs/tz.md.",
    version="0.6.0",
    openapi_tags=TAGS,
)

class UnhandledExceptionMiddleware:
    """Ловит необработанные исключения внутри RequestLogMiddleware:
    пишет ERROR с request_id и трассировкой, клиенту возвращает 500 без деталей.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        try:
            await self.app(scope, receive, send)
        except HTTPException:
            raise
        except Exception as exc:
            logging.getLogger("app").error(
                "Необработанная ошибка: %s %s",
                scope["method"], scope["path"],
                exc_info=(type(exc), exc, exc.__traceback__),
                extra={"method": scope["method"], "path": scope["path"]},
            )
            response = JSONResponse(status_code=500, content={"detail": "Внутренняя ошибка сервера"})
            await response(scope, receive, send)


app.add_middleware(UnhandledExceptionMiddleware)
app.add_middleware(RequestLogMiddleware)


app.include_router(system.router)
app.include_router(catalog.router)
app.include_router(events.router)
app.include_router(auth.router)
app.include_router(registrations.router)
app.include_router(me.router)
app.include_router(live.router)

setup_admin(app)