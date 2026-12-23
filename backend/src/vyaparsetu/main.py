from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from vyaparsetu import __version__
from vyaparsetu.api.errors import register_error_handlers
from vyaparsetu.api.routes import router as system_router
from vyaparsetu.core.config import get_settings
from vyaparsetu.core.ids import new_request_id


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="VyaparSetu API",
        version=__version__,
        description=(
            "Owner-facing MSME financial health and cash-decision copilot "
            "(TechFiesta '27 FT-06 synthetic-data prototype)."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def attach_request_id(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = request.headers.get("X-Request-Id") or new_request_id()
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-Id"] = request_id
        return response

    register_error_handlers(app)
    app.include_router(system_router)
    return app


app = create_app()
