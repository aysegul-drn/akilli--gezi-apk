import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Literal, TypeVar

T = TypeVar("T")

CircuitState = Literal["closed", "open", "half_open"]


class CircuitOpenError(RuntimeError):
    """Devre kesici (circuit breaker) açıkken çağrı engellendiğinde fırlatılır."""


class CircuitBreaker:
    """Sağlayıcı bazlı basit ve hafif devre kesici.

    Ardışık `failure_threshold` hata sonrası devre açılır; `recovery_seconds`
    geçince tek bir deneme (half_open) için izin verilir.
    """

    def __init__(
        self,
        *,
        failure_threshold: int = 3,
        recovery_seconds: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._failure_threshold = max(1, failure_threshold)
        self._recovery_seconds = max(0.1, recovery_seconds)
        self._clock = clock
        self._failure_count = 0
        self._opened_at: float | None = None

    @property
    def state(self) -> CircuitState:
        if self._opened_at is None:
            return "closed"
        elapsed = self._clock() - self._opened_at
        if elapsed >= self._recovery_seconds:
            return "half_open"
        return "open"

    def allow_request(self) -> bool:
        return self.state != "open"

    def record_success(self) -> None:
        self._failure_count = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._failure_count += 1
        if self._failure_count >= self._failure_threshold:
            self._opened_at = self._clock()


async def execute_with_resilience(
    coro_factory: Callable[[], Awaitable[T]],
    *,
    timeout_seconds: float,
    max_retries: int,
    retry_backoff_seconds: float,
    circuit_breaker: CircuitBreaker,
) -> T:
    """Zaman aşımı, üstel geri çekilmeli yeniden deneme ve devre kesici ile çağrı çalıştırır."""
    if not circuit_breaker.allow_request():
        raise CircuitOpenError("Sağlayıcı devre kesicisi açık.")

    last_error: Exception | None = None
    attempts = max(1, max_retries + 1)

    for attempt in range(attempts):
        try:
            result = await asyncio.wait_for(coro_factory(), timeout=timeout_seconds)
            circuit_breaker.record_success()
            return result
        except Exception as exc:
            last_error = exc
            if attempt < attempts - 1 and retry_backoff_seconds > 0:
                await asyncio.sleep(retry_backoff_seconds * (2**attempt))

    circuit_breaker.record_failure()
    if last_error is None:
        raise RuntimeError("Resilience execution failed without an exception")
    raise last_error
