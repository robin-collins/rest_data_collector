import errno
import hmac
import os
import re
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "/app/output_folder"))
API_KEY = os.getenv("API_KEY")

MAX_FILENAME_LENGTH = 128
MAX_WRITABLE_DATA_LENGTH = 1_000_000
FILENAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
RESERVED_FILENAMES = {".", ".."}

app = FastAPI(title="REST Data Collector")


class AppendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=False)

    filename: str = Field(
        ...,
        min_length=1,
        max_length=MAX_FILENAME_LENGTH,
        description="Output file name. Must contain only ASCII letters, numbers, dots, underscores, and hyphens.",
        examples=["example.txt"],
    )
    writable_data: str = Field(
        ...,
        min_length=1,
        max_length=MAX_WRITABLE_DATA_LENGTH,
        description="UTF-8 text data to append to the file.",
    )

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, value: str) -> str:
        path = Path(value)
        if path.name != value or value in RESERVED_FILENAMES:
            raise ValueError("filename must be a simple file name without path separators")
        if not FILENAME_PATTERN.fullmatch(value):
            raise ValueError(
                "filename must start with an ASCII letter or number and contain only ASCII letters, numbers, dots, underscores, and hyphens"
            )
        return value


class AppendResponse(BaseModel):
    message: str
    filename: str


class HealthResponse(BaseModel):
    status: str


def require_configured_api_key() -> str:
    if not API_KEY:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API_KEY environment variable is not configured",
        )
    return API_KEY


def validate_api_key(x_api_key: str | None) -> None:
    expected_api_key = require_configured_api_key()
    if not x_api_key or not hmac.compare_digest(x_api_key, expected_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )


def append_to_output_file(filename: str, writable_data: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_file = OUTPUT_DIR / filename
    flags = os.O_APPEND | os.O_CREAT | os.O_WRONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW

    try:
        file_descriptor = os.open(output_file, flags, 0o600)
    except OSError as exc:
        if exc.errno in {errno.ELOOP, errno.EISDIR}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="filename must refer to a regular file inside the output directory",
            ) from exc
        raise

    with os.fdopen(file_descriptor, "a", encoding="utf-8") as file_handle:
        file_handle.write(writable_data)


@app.get("/health", response_model=HealthResponse)
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/append", status_code=status.HTTP_201_CREATED, response_model=AppendResponse)
def append_data(
    payload: AppendRequest,
    x_api_key: Annotated[str | None, Header(max_length=256)] = None,
) -> dict[str, str]:
    validate_api_key(x_api_key)
    append_to_output_file(payload.filename, payload.writable_data)
    return {"message": "Data appended successfully", "filename": payload.filename}
