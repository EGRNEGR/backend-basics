from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.errors import DomainError

CODES = {
    "INVALID_REQUEST": 400,
    "UNAUTHORIZED": 401,
    "FORBIDDEN": 403,
    "NOT_FOUND": 404,
    "VALIDATION_ERROR": 422,
    "NON_WORKING_DAY": 422,
    "SLOT_TAKEN": 409,
    "IDEMPOTENCY_MISMATCH": 409,
    "RESOURCE_INACTIVE": 409,
    "BOOKING_LIMIT_REACHED": 409,
    "INVALID_STATE": 409,
    "ALREADY_INSTALLED": 409,
    "EQUIPMENT_IN_USE": 409,
}


def error(http_code, code, message, details=None):
    body = {"code": code, "message": message, "details": details or [], "request_id": uuid4().hex}
    headers = {"WWW-Authenticate": "Bearer"} if http_code == 401 else {}
    return JSONResponse({"error": body}, status_code=http_code, headers=headers)


async def domain(request: Request, exc: DomainError):
    details = []
    if exc.field:
        details.append({"field": exc.field, "issue": "business_rule", "message": str(exc)})
    return error(CODES[exc.code], exc.code, str(exc), details)


async def invalid(request: Request, exc: RequestValidationError):
    details = []
    for item in exc.errors():
        if item["type"] == "json_invalid":
            return error(400, "INVALID_REQUEST", "Ошибка в синтаксисе JSON")
        field = ".".join(map(str, item["loc"][1:]))
        issue = "required" if item["type"] == "missing" else item["type"]
        details.append({"field": field, "issue": issue, "message": item["msg"]})
    return error(422, "VALIDATION_ERROR", "Проверьте параметры запроса", details)


async def http_error(request: Request, exc: HTTPException):
    if exc.status_code == 404:
        return error(404, "NOT_FOUND", "Адрес не найден")
    return error(exc.status_code, "INVALID_REQUEST", "Запрос не поддерживается")


async def internal(request: Request, exc: Exception):
    return error(500, "INTERNAL_ERROR", "Не удалось обработать запрос")


def register(app):
    app.add_exception_handler(DomainError, domain)
    app.add_exception_handler(RequestValidationError, invalid)
    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(Exception, internal)
