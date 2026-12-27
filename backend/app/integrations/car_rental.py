from typing import Any

import httpx
from pydantic import SecretStr

from app.integrations.base import Provider, haversine_distance_m
from app.schemas.integrations import ExternalOption, ExternalSearchQuery, ProviderCategory

_MOCK_OFFICES: tuple[dict[str, Any], ...] = (
    {
        "id": "rental-taksim-merkez",
        "name": "Taksim Merkez Araç Kiralama Ofisi",
        "lat": 41.0369,
        "lng": 28.9850,
        "price_try": 1650.0,
        "rating": 4.5,
        "address": "Cumhuriyet Cad., Beyoğlu / İstanbul",
        "brand": "Anadolu Rent",
        "vehicle_types": "Ekonomi, SUV, Elektrikli",
        "hours": "08:00 - 22:00",
    },
    {
        "id": "rental-sirkeci-gar",
        "name": "Sirkeci Gar Araç Kiralama",
        "lat": 41.0151,
        "lng": 28.9770,
        "price_try": 1490.0,
        "rating": 4.3,
        "address": "Ankara Cad., Fatih / İstanbul",
        "brand": "Marmara Filo",
        "vehicle_types": "Ekonomi, Sedan",
        "hours": "07:30 - 21:00",
    },
    {
        "id": "rental-bartin-merkez",
        "name": "Bartın Merkez Oto Kiralama",
        "lat": 41.6358,
        "lng": 32.3375,
        "price_try": 1350.0,
        "rating": 4.4,
        "address": "Kemerköprü Mah., Merkez / Bartın",
        "brand": "Batı Karadeniz Rent",
        "vehicle_types": "Ekonomi, SUV",
        "hours": "08:30 - 20:00",
    },
)


class MockCarRentalProvider(Provider):
    """Yerel geliştirme ve test için örnek araç kiralama ofisleri sağlayıcısı."""

    name = "mock-car-rental"
    category: ProviderCategory = "car_rental"

    async def search(self, query: ExternalSearchQuery) -> list[ExternalOption]:
        results: list[ExternalOption] = []
        for raw in _MOCK_OFFICES:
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
                            "brand": raw["brand"],
                            "vehicle_types": raw["vehicle_types"],
                            "hours": raw["hours"],
                        },
                    )
                )

        if not results:
            lat_offset = min(0.004, query.radius_m / 200_000)
            sample_lat = max(-89.9, min(89.9, query.lat - lat_offset))
            sample_lng = max(-179.9, min(179.9, query.lng + lat_offset))
            dist = haversine_distance_m(query.lat, query.lng, sample_lat, sample_lng)
            if dist <= query.radius_m:
                results.append(
                    ExternalOption(
                        id=f"rental-nearby-{round(query.lat, 3)}-{round(query.lng, 3)}",
                        category=self.category,
                        provider=self.name,
                        name="Bölge Merkez Araç Kiralama Ofisi",
                        lat=sample_lat,
                        lng=sample_lng,
                        distance_m=dist,
                        price_try=1550.0,
                        rating=4.3,
                        address="Rota çevresi",
                        details={
                            "brand": "Gezi Filo",
                            "vehicle_types": "Ekonomi, SUV",
                            "hours": "08:00 - 20:00",
                        },
                    )
                )

        results.sort(key=lambda item: item.distance_m)
        return results


class HttpCarRentalProvider(Provider):
    """Gerçek araç kiralama ofisleri API adaptörü."""

    name = "http-car-rental"
    category: ProviderCategory = "car_rental"

    def __init__(self, http: httpx.AsyncClient, *, base_url: str, api_key: SecretStr) -> None:
        self._http = http
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key

    async def search(self, query: ExternalSearchQuery) -> list[ExternalOption]:
        if not self._base_url:
            raise RuntimeError("CAR_RENTAL_API_URL yapılandırılmamış.")

        headers: dict[str, str] = {"Accept": "application/json"}
        secret = self._api_key.get_secret_value()
        if secret:
            headers["Authorization"] = f"Bearer {secret}"

        response = await self._http.get(
            f"{self._base_url}/offices/search",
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
                        "brand": str(raw.get("brand", "")),
                        "vehicle_types": str(raw.get("vehicle_types", "")),
                        "hours": str(raw.get("hours", "")),
                    },
                )
            )
        results.sort(key=lambda item: item.distance_m)
        return results
