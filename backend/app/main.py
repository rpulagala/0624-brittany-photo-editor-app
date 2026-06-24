from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import router as api_v1_router
from app.core.config import get_settings
from app.integrations.ai_errors import AiNotConfiguredError
from app.integrations.messaging_errors import MessagingNotConfiguredError
from app.integrations.storage import StorageNotConfiguredError

settings = get_settings()

app = FastAPI(title="Hair Restoration & Wig Business Management Platform API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(StorageNotConfiguredError)
async def storage_not_configured_handler(request: Request, exc: StorageNotConfiguredError):
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "Photo storage is not configured yet"},
    )


@app.exception_handler(MessagingNotConfiguredError)
async def messaging_not_configured_handler(request: Request, exc: MessagingNotConfiguredError):
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "Messaging provider is not configured yet"},
    )


@app.exception_handler(AiNotConfiguredError)
async def ai_not_configured_handler(request: Request, exc: AiNotConfiguredError):
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "AI assistant is not configured yet"},
    )


app.include_router(api_v1_router)
