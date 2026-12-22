import logging
from typing import Any

from fastapi import FastAPI,Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

class ErrorBody(BaseModel):
    code:str
    message:str
    details:Any | None = None

class ErrorResponse(BaseModel):
    error:ErrorBody


class AppException(Exception):
    "Base class for all business exceptions"

    status_code:int = 500
    code:str = "Internal_error"

    def __init__(self, message:str) -> None:
        super().__init__(message)
        self.message = message

class NotFoundException(AppException):
    status_code = 404
    code = "not_found"


class UnauthorizedException(AppException):
    status_code = 401
    code = "unauthorized"


class ForbiddenException(AppException):
    status_code = 403
    code = "forbidden"

class AlreadyExistsException(AppException):
    status_code = 409
    code = "already_exists"

class ResourceInUseException(AppException):
    status_code = 409
    code = "resource_in_use"


class InvalidStatusTransitionException(AppException):
    status_code = 409
    code = "invalid_status_transition"

class BusinessRuleException(AppException):
    status_code = 422
    code = "business_rule_violation"


class ExternalServiceError(AppException):
    status_code = 502
    code = "external_service_error"


class ExternalServiceTimeout(AppException):
    status_code = 504
    code = "external_service_timeout"


class ServiceUnavailableException(AppException):
    status_code = 503
    code = "service_unavailable"


ERROR_RESPONSES:dict[int | str,dict[str,Any]] = {
    401: {"model":ErrorResponse,"description":"Authentication required"},
    403: {"model":ErrorResponse,"description":"Forbidden action"},
    404: {"model":ErrorResponse,"description":"Ressource introuvable"},
    409: {"model":ErrorResponse,"description":"Conflit"},
    422: {"model":ErrorResponse,"description":"Data Invalid"},
}

def _error(status_code:int,code:str,message:str,details:Any|None=None) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code,message=message,details=details))
    return JSONResponse(status_code=status_code,content=body.model_dump())

def register_exception_handlers(app:FastAPI) -> None:

    @app.exception_handler(AppException)
    async def handle_app_exception(request,exc:AppException) -> JSONResponse:
        logger.warning(
                "%s %s -> %s: %s", request.method, request.url.path, exc.code, exc.message

        )
        return _error(exc.status_code,exc.code,exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request:Request,exc:RequestValidationError)-> JSONResponse:
        return _error(422,"validation_error","data send was invalid",jsonable_encoder(exc.errors()),)


    @app.exception_handler(StarletteHTTPException)
    async def handle_http(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return _error(exc.status_code, "http_error", str(exc.detail))

    @app.exception_handler(IntegrityError)
    async def handle_integrity(request: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning(
            "Integrity error on %s %s: %s", request.method, request.url.path, exc.orig
        )
        return _error(
            409,
            "integrity_error",
            "Operation violates a data integrity constraint.",
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return _error(500, "internal_error", "internal error")