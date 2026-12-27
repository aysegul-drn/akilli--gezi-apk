"""Sesli rehber üretim, durum sorgulama ve HTTP Range akış API uçları (Faz 6–7).

Güvenlik:
- Üretim başlatma (`POST`) oturum + CSRF + kullanıcı bazlı rate limit gerektirir.
- Ses akışı (`GET .../stream`) oturum gerektirir ve `Range` başlığı RFC 9110'a göre doğrulanır.
- Ses dosyaları private MinIO/S3 bucket'tan sunulur.
"""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Path, Response, status
from fastapi.responses import StreamingResponse

from app.api.deps import (
    AudioGuideServiceDep,
    AudioTaskDispatcherDep,
    RateLimiterDep,
    get_current_user,
    require_csrf,
)
from app.core.config import get_settings
from app.core.i18n import Locale
from app.models.user import User
from app.schemas.audio_guide import (
    AudioGuideGenerateRequest,
    AudioGuideListResponse,
    AudioGuideResponse,
    VoiceCatalogResponse,
)
from app.services.audio_guide_service import AudioGuideService, AudioGuideView
from app.services.audio_stream import (
    STREAM_CHUNK_BYTES,
    RangeNotSatisfiableError,
    parse_range_header,
)
from app.services.tts import AVAILABLE_VOICES

router = APIRouter(prefix="/api/v1", tags=["sesli-rehber"])


def _serialize(view: AudioGuideView) -> AudioGuideResponse:
    return AudioGuideResponse(
        id=view.id,
        poi_id=view.poi_id,
        locale=view.locale,
        status=view.status,
        voice=view.voice,
        provider=view.provider,
        duration_seconds=view.duration_seconds,
        attempts=view.attempts,
        audio_url=view.audio_url,
        reused=view.reused,
    )


@router.get("/audio-guides/voices", response_model=VoiceCatalogResponse)
async def list_voices() -> VoiceCatalogResponse:
    settings = get_settings()
    provider_voices = AVAILABLE_VOICES.get(settings.tts_provider, {})
    return VoiceCatalogResponse(
        provider=settings.tts_provider,
        voices={locale: list(voices) for locale, voices in provider_voices.items()},
    )


@router.get("/pois/{poi_id}/audio-guides", response_model=AudioGuideListResponse)
async def list_poi_audio_guides(
    poi_id: Annotated[int, Path(ge=1)],
    service: AudioGuideServiceDep,
) -> AudioGuideListResponse:
    views = await service.list_guides(poi_id)
    return AudioGuideListResponse(items=[_serialize(v) for v in views])


@router.get("/pois/{poi_id}/audio-guides/{locale}", response_model=AudioGuideResponse)
async def get_poi_audio_guide(
    poi_id: Annotated[int, Path(ge=1)],
    locale: Locale,
    service: AudioGuideServiceDep,
) -> AudioGuideResponse:
    view = await service.get_guide(poi_id, locale)
    return _serialize(view)


@router.post(
    "/pois/{poi_id}/audio-guides",
    response_model=AudioGuideResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_csrf)],
)
async def generate_poi_audio_guide(
    poi_id: Annotated[int, Path(ge=1)],
    payload: AudioGuideGenerateRequest,
    user: Annotated[User, Depends(get_current_user)],
    service: AudioGuideServiceDep,
    dispatcher: AudioTaskDispatcherDep,
    limiter: RateLimiterDep,
) -> AudioGuideResponse:
    settings = get_settings()
    await limiter.check(
        f"audio_generate:user:{user.id}",
        limit=settings.audio_generate_user_limit,
        window_seconds=settings.audio_generate_window_seconds,
    )
    view = await service.request_generation(
        poi_id=poi_id,
        locale=payload.locale,
        voice=payload.voice,
        dispatcher=dispatcher,
    )
    return _serialize(view)


async def _iter_storage_chunks(
    service: AudioGuideService,
    storage_key: str,
    start: int,
    end: int,
) -> AsyncIterator[bytes]:
    """Ses verisini küçük parçalar halinde (64 KiB) okuyup akışa verir."""
    offset = start
    while offset <= end:
        chunk_end = min(end, offset + STREAM_CHUNK_BYTES - 1)
        yield await service.read_audio_range(storage_key, offset, chunk_end)
        offset = chunk_end + 1


@router.get("/pois/{poi_id}/audio-guides/{locale}/stream")
async def stream_poi_audio_guide(
    poi_id: Annotated[int, Path(ge=1)],
    locale: Locale,
    _user: Annotated[User, Depends(get_current_user)],
    service: AudioGuideServiceDep,
    range_header: Annotated[str | None, Header(alias="Range")] = None,
) -> Response:
    """HTTP Range (206 Partial Content) destekli sesli rehber akışı."""
    target = await service.get_stream_target(poi_id, locale)
    total_size = target.meta.size
    etag = target.meta.etag or (f'"{target.content_hash[:16]}"' if target.content_hash else None)

    base_headers: dict[str, str] = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "private, max-age=3600",
    }
    if etag:
        base_headers["ETag"] = etag

    if range_header is not None:
        try:
            byte_range = parse_range_header(range_header, total_size)
        except RangeNotSatisfiableError:
            return Response(
                status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
                headers={
                    "Content-Range": f"bytes */{total_size}",
                    "Accept-Ranges": "bytes",
                },
            )

        headers = {
            **base_headers,
            "Content-Range": f"bytes {byte_range.start}-{byte_range.end}/{total_size}",
            "Content-Length": str(byte_range.length),
        }
        return StreamingResponse(
            _iter_storage_chunks(service, target.storage_key, byte_range.start, byte_range.end),
            status_code=status.HTTP_206_PARTIAL_CONTENT,
            media_type=target.meta.content_type,
            headers=headers,
        )

    if total_size == 0:
        return Response(
            content=b"",
            status_code=status.HTTP_200_OK,
            media_type=target.meta.content_type,
            headers={**base_headers, "Content-Length": "0"},
        )

    headers = {
        **base_headers,
        "Content-Length": str(total_size),
    }
    return StreamingResponse(
        _iter_storage_chunks(service, target.storage_key, 0, total_size - 1),
        status_code=status.HTTP_200_OK,
        media_type=target.meta.content_type,
        headers=headers,
    )
