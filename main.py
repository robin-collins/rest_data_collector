import os
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field, field_validator

OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "/app/output_folder"))
API_KEY = os.getenv("API_KEY")

app = FastAPI(title="REST Data Collector")


class AppendRequest(BaseModel):
    filename: str = Field(..., min_length=1)
    writable_data: str

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, value: str) -> str:
        path = Path(value)
        if path.name != value or value in {".", ".."}:
            raise ValueError("filename must be a simple file name without path separators")
        return value


def require_configured_api_key() -> str:
    if not API_KEY:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API_KEY environment variable is not configured",
        )
    return API_KEY


def validate_api_key(x_api_key: str | None) -> None:
    expected_api_key = require_configured_api_key()
    if x_api_key != expected_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/append", status_code=status.HTTP_201_CREATED)
def append_data(payload: AppendRequest, x_api_key: str | None = Header(default=None)) -> dict[str, str]:
    validate_api_key(x_api_key)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_file = OUTPUT_DIR / payload.filename
    with output_file.open("a", encoding="utf-8") as file_handle:
        file_handle.write(payload.writable_data)
    return {"message": "Data appended successfully", "filename": payload.filename}
