from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    NotFoundError,
)
from app.routers.v1 import (
    account_router,
    auth_router,
    category_router,
    transaction_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("SERVER - Server running...")
    yield
    print("SERVER - Shutting down...")


app = FastAPI(
    title="Budgeting App API",
    version="1.0.0",
    description="API for managing personal finances - incomes, expenses, categories, and balance",
    lifespan=lifespan,
)

app.include_router(auth_router.router, prefix="/api/v1")
app.include_router(transaction_router.router, prefix="/api/v1")
app.include_router(category_router.router, prefix="/api/v1")
app.include_router(account_router.router, prefix="/api/v1")


STATUS_CODE_BY_ERROR: dict[type[AppError], int] = {
    NotFoundError: 404,
    BadRequestError: 400,
    ConflictError: 409,
}


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    status_code = STATUS_CODE_BY_ERROR.get(type(exc), 500)
    return JSONResponse(status_code=status_code, content={"detail": exc.message})


@app.get("/")
async def root():
    return {"message": "Budgeting App v0.1"}
