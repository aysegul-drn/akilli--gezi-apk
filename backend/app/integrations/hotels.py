from typing import Any

import httpx
from pydantic import SecretStr

from app.integrations.base import Provider, haversine_distance_m
from app.schemas.integrations import ExternalOption, ExternalSearchQuery, ProviderCategory

_MOCK_HOTELS: tuple[dict[str, Any], ...] = (
    {
        "id": "hotel-sultanahmet-konak",
        "name": "Sultanahmet Tarihi Konak Otel",
        "lat": 41.0064,
        "lng": 28.9768,
        "price_try": 3250.0,
        "rating": 4.6,
        "address": "Alemdar Mah., Fatih / İstanbul",
        "stars": 4,
        "breakfast_included": True,
    },
    {
        "id": "hotel-galata-butik",
        "name": "Galata Kulesi Butik Otel",
        "lat": 41.0256,
        "lng": 28.9742,
        "price_try": 4100.0,
        "rating": 4.8,
        "address": "Bereketzade Mah., Beyoğlu / İstanbul",
        "stars": 5,
        "breakfast_included": True,
    },
    {
        "id": "hotel-karakoy-liman",
        "name": "Karaköy Liman Suites",
        "lat": 41.0225,
        "lng": 28.9765,
        "price_try": 2890.0,
        "rating": 4.4,
        "address": "Kemankeş Karamustafapaşa, Beyoğlu / İstanbul",
        "stars": 4,
        "breakfast_included": False,
    },
    {
        "id": "hotel-amasra-sahil",
        "name": "Amasra Kaleiçi Pansiyon",
        "lat": 41.7463,
        "lng": 32.3863,
        "price_try": 1950.0,
        "rating": 4.5,
        "address": "Kaleiçi Mah., Amasra / Bartın",
        "stars": 3,
        "breakfast_included": True,
    },
)


class MockHotelProvider(Provider):
    """Yerel geliştirme ve test için örnek otel sağlayıcısı."""

    name = "mock-hotels"
    category: ProviderCategory = "hotel"

    async def search(self, query: ExternalSearchQuery) -> list[ExternalOption]:
        results: list[ExternalOption] = []
        for raw in _MOCK_HOTELS:
            dist = haversine_distance_m(query.lat, query.lng, raw["lat"], raw["lng"])
            if dist <= query.radius_m:
                results.append(
                    ExternalOption(
                        id=raw["id"],
                        category=self.category,
                        provider=self.name,
                        name=raw["name"],
                        lat=raw["lat"],
                        lng=raw["lng"],
                        distance_m=dist,
                        price_try=raw["price_try"],
                        rating=raw["rating"],
                        address=raw["address"],
                        details={
                            "stars": raw["stars"],
                            "breakfast_included": raw["breakfast_included"],
                        },
                    )
                )

        if not results:
            # Seçilen rota İstanbul/Bartın dışındaysa rota çevresinde örnek bir sonuç üretilir.
            lat_offset = min(0.003, query.radius_m / 200_000)
            sample_lat = max(-89.9, min(89.9, query.lat + lat_offset))
            sample_lng = max(-179.9, min(179.9, query.lng + lat_offset))
            dist = haversine_distance_m(query.lat, query.lng, sample_lat, sample_lng)
            if dist <= query.radius_m:
                results.append(
                    ExternalOption(
                        id=f"hotel-nearby-{round(query.lat, 3)}-{round(query.lng, 3)}",
                        category=self.category,
                        provider=self.name,
                        name="Rota Yakını Doğa Butik Otel",
                        lat=sample_lat,
                        lng=sample_lng,
                        distance_m=dist,
                        price_try=2450.0,
                        rating=4.5,
                        address="Rota çevresi",
                        details={"stars": 4, "breakfast_included": True},
                    )
                )

        results.sort(key=lambda item: item.distance_m)
        return results


class HttpHotelProvider(Provider):
    """Gerçek dış otel arama API'si için HTTP adaptörü (API anahtarı SecretStr ile korunur)."""

    name = "http-hotels"
    category: ProviderCategory = "hotel"

    def __init__(self, http: httpx.AsyncClient, *, base_url: str, api_key: SecretStr) -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key

    async def search(self, query: ExternalSearchQuery) -> list[ExternalOption]:
        if not self._base_url:
            raise RuntimeError("HOTEL_API_URL yapılandırılmamış.")

        headers: dict[str, str] = {"Accept": "application/json"}
        secret = self._api_key.get_secret_value()
        if secret:
            headers["Authorization"] = f"Bearer {secret}"

        response = await self._http.get(
            f"{self._base_url}/hotels/search",
            params={
                "lat": query.lat,
                "lng": query.lng,
                "radius_m": query.radius_m,
            },
            headers=headers,
        )
        response.raise_for_status()
        payload = response.json()
        raw_items = payload.get("items", []) if isinstance(payload, dict) else []

        results: list[ExternalOption] = []
        for raw in raw_items:
            if not isinstance(raw, dict):
                continue
            lat = float(raw["lat"])
            lng = float(raw["lng"])
            dist = haversine_distance_m(query.lat, query.lng, lat, lng)
            if dist > query.radius_m:
                continue
            results.append(
                ExternalOption(
                    id=str(raw.get("id", "")),
                    category=self.category,
                    provider=self.name,
                    name=str(raw.get("name", "")),
                    lat=lat,
                    lng=lng,
                    distance_m=dist,
                    price_try=float(raw["price_try"]) if raw.get("price_try") is not None else None,
                    rating=float(raw["rating"]) if raw.get("rating") is not None else None,
                    address=str(raw["address"]) if raw.get("address") is not None else None,
                    external_url=str(raw["url"]) if raw.get("url") is not None else None,
                    details={
                        "stars": int(raw.get("stars", 0)),
                        "breakfast_included": bool(raw.get("breakfast_included", False)),
                    },
                )
            )
        results.sort(key=lambda item: item.distance_m)
        return results
