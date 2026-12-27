import math
from abc import ABC, abstractmethod

from app.schemas.integrations import ExternalOption, ExternalSearchQuery, ProviderCategory

_EARTH_RADIUS_M = 6_371_000.0


def haversine_distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """İki WGS84 koordinatı arasındaki yaklaşık metre mesafesini (Haversine) hesaplar."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return round(_EARTH_RADIUS_M * c, 1)


class Provider(ABC):
    """Tüm harici sağlayıcı adaptörlerinin (otel, araç kiralama, toplu taşıma) ortak arayüzü."""

    name: str
    category: ProviderCategory

    @abstractmethod
    async def search(self, query: ExternalSearchQuery) -> list[ExternalOption]:
        """Verilen koordinat ve yarıçap içindeki seçenekleri döndürür."""
