from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_audio_guide_service, get_current_user
from app.main import create_app
from app.services.audio_guide_service import AudioStreamTarget
from app.services.audio_stream import (
    ByteRange,
    RangeNotSatisfiableError,
    parse_range_header,
)
from app.services.errors import AudioNotReadyError, NotAuthenticatedError, NotFoundError
from app.services.storage import AudioObjectMeta

SAMPLE_AUDIO = bytes(range(256)) * 4  # 1024 bayt


class TestParseRangeHeader:
    def test_explicit_start_and_end(self) -> None:
        assert parse_range_header("bytes=0-99", 1024) == ByteRange(0, 99)

    def test_open_ended_range_clamped_to_max_chunk(self) -> None:
        result = parse_range_header("bytes=100-", 10_000, max_range_bytes=500)
        assert result == ByteRange(100, 599)

    def test_open_ended_range_reaches_eof(self) -> None:
        assert parse_range_header("bytes=900-", 1024) == ByteRange(900, 1023)

    def test_suffix_range(self) -> None:
        assert parse_range_header("bytes=-128", 1024) == ByteRange(896, 1023)

    def test_suffix_larger_than_file_returns_full_file(self) -> None:
        assert parse_range_header("bytes=-5000", 1024) == ByteRange(0, 1023)

    def test_end_past_eof_clamped_to_last_byte(self) -> None:
        assert parse_range_header("bytes=900-9999", 1024) == ByteRange(900, 1023)

    @pytest.mark.parametrize(
        "header",
        [
            "items=0-10",
            "bytes=",
            "bytes=-",
            "bytes=-0",
            "bytes=abc-def",
            "bytes=0-10, 20-30",
            "bytes=500-100",
            "bytes=1024-1025",
            "bytes=2000-",
        ],
    )
    def test_invalid_or_unsatisfiable_ranges_raise(self, header: str) -> None:
        with pytest.raises(RangeNotSatisfiableError) as exc_info:
            parse_range_header(header, 1024)
        assert exc_info.value.total_size == 1024

    def test_empty_file_raises(self) -> None:
        with pytest.raises(RangeNotSatisfiableError):
            parse_range_header("bytes=0-0", 0)


def _make_stream_client(
    *,
    authenticated: bool = True,
    audio_bytes: bytes = SAMPLE_AUDIO,
) -> tuple[TestClient, AsyncMock]:
    app = create_app()
    fake_service = AsyncMock()
    fake_service.get_stream_target.return_value = AudioStreamTarget(
        storage_key="audio/1/tr/abc123.mp3",
        content_hash="abc1234567890abcdef",
        meta=AudioObjectMeta(
            size=len(audio_bytes),
            content_type="audio/mpeg",
            etag='"etag-123"',
        ),
    )

    async def _read_range(_key: str, start: int, end: int) -> bytes:
        return audio_bytes[start : end + 1]

    fake_service.read_audio_range.side_effect = _read_range

    app.dependency_overrides[get_audio_guide_service] = lambda: fake_service
    if authenticated:
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=7)
    else:

        def _deny() -> None:
            raise NotAuthenticatedError

        app.dependency_overrides[get_current_user] = _deny

    return TestClient(app), fake_service


def test_stream_requires_authentication() -> None:
    client, _ = _make_stream_client(authenticated=False)
    response = client.get("/api/v1/pois/1/audio-guides/tr/stream")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


def test_stream_without_range_returns_200_full_audio() -> None:
    client, _ = _make_stream_client()
    response = client.get("/api/v1/pois/1/audio-guides/tr/stream")
    assert response.status_code == 200
    assert response.content == SAMPLE_AUDIO
    assert response.headers["accept-ranges"] == "bytes"
    assert response.headers["content-length"] == str(len(SAMPLE_AUDIO))
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.headers["cache-control"] == "private, max-age=3600"
    assert response.headers["etag"] == '"etag-123"'


def test_stream_with_range_returns_206_partial_content() -> None:
    client, _ = _make_stream_client()
    response = client.get(
        "/api/v1/pois/1/audio-guides/tr/stream",
        headers={"Range": "bytes=200-399"},
    )
    assert response.status_code == 206
    assert response.content == SAMPLE_AUDIO[200:400]
    assert response.headers["content-range"] == f"bytes 200-399/{len(SAMPLE_AUDIO)}"
    assert response.headers["content-length"] == "200"
    assert response.headers["accept-ranges"] == "bytes"
    assert response.headers["cache-control"] == "private, max-age=3600"


def test_stream_with_invalid_range_returns_416() -> None:
    client, _ = _make_stream_client()
    response = client.get(
        "/api/v1/pois/1/audio-guides/tr/stream",
        headers={"Range": "bytes=9999-10000"},
    )
    assert response.status_code == 416
    assert response.headers["content-range"] == f"bytes */{len(SAMPLE_AUDIO)}"
    assert response.headers["accept-ranges"] == "bytes"


def test_stream_returns_409_when_guide_not_ready() -> None:
    client, fake_service = _make_stream_client()
    fake_service.get_stream_target.side_effect = AudioNotReadyError
    response = client.get("/api/v1/pois/1/audio-guides/tr/stream")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "audio_not_ready"


def test_stream_returns_404_when_guide_missing() -> None:
    client, fake_service = _make_stream_client()
    fake_service.get_stream_target.side_effect = NotFoundError
    response = client.get("/api/v1/pois/99/audio-guides/tr/stream")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
