from redis.asyncio import Redis

from app.core.config import Settings


def create_redis(settings: Settings) -> Redis:
    """Redis istemcisi. Bağlantı ilk komutta açılır (import / başlatma anında değil).

    Uzak sağlayıcıların `REDIS_URL` ayarı ve yerel host/parola ayarları desteklenir.
    Zaman aşımları kısa tutulur: Redis yavaşsa istek sonsuza kadar beklemez.
    """
    return Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=2.0,
        socket_timeout=2.0,
        health_check_interval=30,
    )
