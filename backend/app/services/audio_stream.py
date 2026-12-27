"""HTTP Range (RFC 9110) başlığı ayrıştırma ve doğrulama yardımcıları.

Güvenlik:
- Yalnızca tekil `bytes=` aralıkları kabul edilir (multi-range DoS vektörü reddedilir).
- Negatif, sayısal olmayan veya dosya boyutu dışındaki aralıklar 416 ile reddedilir.
- Tek bir yanıtta dönecek en fazla bayt miktarı sınırlandırılır (`max_chunk_size`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

DEFAULT_MAX_RANGE_BYTES = 1024 * 1024  # 1 MiB
STREAM_CHUNK_BYTES = 64 * 1024  # 64 KiB

_RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")


class RangeNotSatisfiableError(Exception):
    """İstenen HTTP Range aralığı geçersiz veya dosya boyutunun dışında."""

    def __init__(self, total_size: int) -> None:
        super().__init__("range_not_satisfiable")
        self.total_size = total_size


@dataclass(frozen=True)
class ByteRange:
    """Kapsayıcı [start, end] bayt aralığı."""

    start: int
    end: int

    @property
    def length(self) -> int:
        return self.end - self.start + 1


def parse_range_header(
    range_header: str,
    total_size: int,
    *,
    max_range_bytes: int = DEFAULT_MAX_RANGE_BYTES,
) -> ByteRange:
    """`Range: bytes=...` başlığını doğrular ve [start, end] aralığını döner."""
    if total_size <= 0:
        raise RangeNotSatisfiableError(total_size)

    cleaned = range_header.strip()
    match = _RANGE_RE.match(cleaned)
    if match is None:
        raise RangeNotSatisfiableError(total_size)

    start_str, end_str = match.groups()
    if not start_str and not end_str:
        raise RangeNotSatisfiableError(total_size)

    if not start_str:
        # Sonek aralığı: bytes=-500 (son 500 bayt)
        suffix_length = int(end_str)
        if suffix_length <= 0:
            raise RangeNotSatisfiableError(total_size)
        start = max(0, total_size - suffix_length)
        end = total_size - 1
    else:
        start = int(start_str)
        if start >= total_size:
            raise RangeNotSatisfiableError(total_size)
        if end_str:
            end = min(int(end_str), total_size - 1)
            if end < start:
                raise RangeNotSatisfiableError(total_size)
        else:
            # Açık uçlu aralık: bytes=start- (bant genişliği ve bellek için sınırla)
            end = min(total_size - 1, start + max_range_bytes - 1)

    if end - start + 1 > max_range_bytes:
        end = start + max_range_bytes - 1

    return ByteRange(start=start, end=end)
