import html
import re
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

ProviderCategory = Literal["hotel", "car_rental", "transit"]
ProviderStatus = Literal["ok", "unavailable", "circuit_open"]

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_WHITESPACE_RE = re.compile(r"\s+")


def sanitize_text(value: str, *, max_length: int = 200) -> str:
    """Dış sağlayıcı metinlerini kontrol karakterlerinden ve HTML/XSS riskinden temizler."""
    cleaned = _CONTROL_CHARS_RE.sub("", value)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    escaped = html.escape(cleaned, quote=True)
    return escaped[:max_length]


def sanitize_url(value: str | None) -> str | None:
    """Yalnızca güvenli http/https URL'lerine izin verir; tehlikeli şemaları reddeder."""
    if not value:
        return None
    stripped = _CONTROL_CHARS_RE.sub("", value).strip()
    parsed = urlparse(stripped)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return stripped[:500]


class ExternalSearchQuery(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0)
    lng: float = Field(ge=-180.0, le=180.0)
    radius_m: int = Field(default=2000, ge=100, le=25000)
    categories: list[ProviderCategory] = Field(
        default_factory=lambda: ["hotel", "car_rental", "transit"],
        min_length=1,
        max_length=3,
    )


class ExternalOption(BaseModel):
    id: str = Field(min_length=1, max_length=120)
    category: ProviderCategory
    provider: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    lat: float = Field(ge=-90.0, le=90.0)
    lng: float = Field(ge=-180.0, le=180.0)
    distance_m: float = Field(ge=0.0)
    price_try: float | None = Field(default=None, ge=0.0)
    rating: float | None = Field(default=None, ge=0.0, le=5.0)
    address: str | None = Field(default=None, max_length=250)
    details: dict[str, str | int | float | bool] = Field(default_factory=dict)
    external_url: str | None = None

    @field_validator("id", "provider", "name", mode="before")
    @classmethod
    def _sanitize_required_text(cls, v: object) -> str:
        return sanitize_text(str(v), max_length=200)

    @field_validator("address", mode="before")
    @classmethod
    def _sanitize_optional_address(cls, v: object) -> str | None:
        if v is None:
            return None
        cleaned = sanitize_text(str(v), max_length=250)
        return cleaned or None

    @field_validator("external_url", mode="before")
    @classmethod
    def _validate_url(cls, v: object) -> str | None:
        if v is None:
            return None
        return sanitize_url(str(v))

    @field_validator("details", mode="before")
    @classmethod
    def _sanitize_details(cls, v: object) -> dict[str, str | int | float | bool]:
        if not isinstance(v, dict):
            return {}
        sanitized: dict[str, str | int | float | bool] = {}
        for key, val in v.items():
            safe_key = sanitize_text(str(key), max_length=50)
            if not safe_key:
                continue
            if isinstance(val, bool | int | float):
                sanitized[safe_key] = val
            elif val is not None:
                sanitized[safe_key] = sanitize_text(str(val), max_length=150)
        return sanitized


class ProviderSectionResult(BaseModel):
    category: ProviderCategory
    provider: str
    status: ProviderStatus
    cached: bool = False
    items: list[ExternalOption] = Field(default_factory=list)
    error_code: str | None = None


class UnifiedRouteOptionsResponse(BaseModel):
    lat: float
    lng: float
    radius_m: int
    sections: list[ProviderSectionResult]
    total_items: int
