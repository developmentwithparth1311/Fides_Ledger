from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from vyaparsetu.schemas.common import ApiErrorDetail, ErrorCode, ErrorEnvelope

ERROR_STATUS_MAP: dict[ErrorCode, int] = {
    ErrorCode.CONSENT_REQUIRED: 403,
    ErrorCode.CONSENT_EXPIRED: 403,
    ErrorCode.CONSENT_REVOKED: 403,
    ErrorCode.SCOPE_VIOLATION: 403,
    ErrorCode.VALIDATION_FAILED: 422,
    ErrorCode.STALE_REVISION: 409,
    ErrorCode.IDEMPOTENCY_CONFLICT: 409,
    ErrorCode.AMBIGUITY_INCOMPLETE: 200,
    ErrorCode.INPUT_UNSUPPORTED: 400,
    ErrorCode.NOT_FOUND: 404,
}


class VyaparSetuError(Exception):
    """Domain/API exception mapped to a safe ErrorEnvelope without echoing raw inputs."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        *,
        status_code: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code or ERROR_STATUS_MAP[code]
        self.details = details


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(VyaparSetuError)
    async def handle_domain_error(request: Request, exc: VyaparSetuError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "req_unknown")
        envelope = ErrorEnvelope(
            request_id=request_id,
            error=ApiErrorDetail(
                code=exc.code,
                message=exc.message,
                details=exc.details,
            ),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=envelope.model_dump(mode="json"),
            headers={"X-Request-Id": request_id},
        )
