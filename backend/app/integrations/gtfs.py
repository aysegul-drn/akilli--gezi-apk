import csv
import io
from dataclasses import dataclass
from pathlib import Path

from app.integrations.base import Provider, haversine_distance_m
from app.schemas.integrations import ExternalOption, ExternalSearchQuery, ProviderCategory


@dataclass(frozen=True)
class GtfsStop:
    stop_id: str
    stop_name: str
    lat: float
    lng: float


@dataclass(frozen=True)
class GtfsRoute:
    route_id: str
    short_name: str
    long_name: str


@dataclass(frozen=True)
class GtfsDeparture:
    stop_id: str
    route_id: str
    headsign: str
    departure_time: str


@dataclass(frozen=True)
class GtfsDataset:
    stops: dict[str, GtfsStop]
    routes: dict[str, GtfsRoute]
    departures_by_stop: dict[str, list[GtfsDeparture]]


# Örnek İETT / İstanbul GTFS veri seti (dış GTFS klasörü yoksa varsayılan kullanılır)
_SAMPLE_STOPS_CSV = """stop_id,stop_name,stop_lat,stop_lon
IETT-1001,Eminönü İskele,41.0175,28.9708
IETT-1002,Sultanahmet Tramvay,41.0061,28.9769
IETT-1003,Karaköy Meydan,41.0226,28.9756
IETT-1004,Taksim Meydan,41.0370,28.9850
IETT-1005,Beşiktaş İskele,41.0422,29.0067
"""

_SAMPLE_ROUTES_CSV = """route_id,route_short_name,route_long_name
R-T1,T1,Bağcılar - Kabataş Tramvay
R-28T,28T,Topkapı - Beşiktaş (İETT)
R-BN1,BN1,Halkalı - Eminönü (İETT)
R-M2,M2,Yenikapı - Hacıosman Metro
"""

_SAMPLE_TRIPS_CSV = """route_id,trip_id,trip_headsign
R-T1,T-T1-1,Kabataş
R-28T,T-28T-1,Beşiktaş
R-BN1,T-BN1-1,Eminönü
R-M2,T-M2-1,Hacıosman
"""

_SAMPLE_STOP_TIMES_CSV = """trip_id,departure_time,stop_id
T-T1-1,09:10:00,IETT-1002
T-T1-1,09:16:00,IETT-1001
T-T1-1,09:20:00,IETT-1003
T-28T-1,09:12:00,IETT-1001
T-28T-1,09:18:00,IETT-1003
T-28T-1,09:30:00,IETT-1005
T-BN1-1,09:15:00,IETT-1001
T-M2-1,09:14:00,IETT-1004
"""


def import_gtfs_from_csv(
    *,
    stops_csv: str,
    routes_csv: str,
    trips_csv: str,
    stop_times_csv: str,
) -> GtfsDataset:
    """Standart GTFS CSV metinlerinden durak, hat ve sefer veri seti oluşturur."""
    stops: dict[str, GtfsStop] = {}
    for row in csv.DictReader(io.StringIO(stops_csv.strip())):
        stop_id = (row.get("stop_id") or "").strip()
        stop_name = (row.get("stop_name") or "").strip()
        if not stop_id or not stop_name:
            continue
        try:
            lat = float(row["stop_lat"])
            lng = float(row["stop_lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
            continue
        stops[stop_id] = GtfsStop(stop_id=stop_id, stop_name=stop_name, lat=lat, lng=lng)

    routes: dict[str, GtfsRoute] = {}
    for row in csv.DictReader(io.StringIO(routes_csv.strip())):
        route_id = (row.get("route_id") or "").strip()
        if not route_id:
            continue
        routes[route_id] = GtfsRoute(
            route_id=route_id,
            short_name=(row.get("route_short_name") or route_id).strip(),
            long_name=(row.get("route_long_name") or "").strip(),
        )

    trip_to_route: dict[str, tuple[str, str]] = {}
    for row in csv.DictReader(io.StringIO(trips_csv.strip())):
        trip_id = (row.get("trip_id") or "").strip()
        route_id = (row.get("route_id") or "").strip()
        headsign = (row.get("trip_headsign") or "").strip()
        if trip_id and route_id in routes:
            trip_to_route[trip_id] = (route_id, headsign)

    departures_by_stop: dict[str, list[GtfsDeparture]] = {}
    for row in csv.DictReader(io.StringIO(stop_times_csv.strip())):
        trip_id = (row.get("trip_id") or "").strip()
        stop_id = (row.get("stop_id") or "").strip()
        departure_time = (row.get("departure_time") or "").strip()
        if trip_id not in trip_to_route or stop_id not in stops:
            continue
        route_id, headsign = trip_to_route[trip_id]
        departures_by_stop.setdefault(stop_id, []).append(
            GtfsDeparture(
                stop_id=stop_id,
                route_id=route_id,
                headsign=headsign,
                departure_time=departure_time,
            )
        )

    return GtfsDataset(stops=stops, routes=routes, departures_by_stop=departures_by_stop)


def import_gtfs_from_directory(directory: Path) -> GtfsDataset:
    """GTFS klasöründen (stops, routes, trips, stop_times) veri içe aktarır."""
    return import_gtfs_from_csv(
        stops_csv=(directory / "stops.txt").read_text(encoding="utf-8"),
        routes_csv=(directory / "routes.txt").read_text(encoding="utf-8"),
        trips_csv=(directory / "trips.txt").read_text(encoding="utf-8"),
        stop_times_csv=(directory / "stop_times.txt").read_text(encoding="utf-8"),
    )


def load_default_gtfs_dataset(data_dir: str = "") -> GtfsDataset:
    """Yapılandırılmış GTFS klasörü varsa oradan, yoksa yerleşik örnek İETT verisinden yükler."""
    if data_dir:
        path = Path(data_dir)
        if path.is_dir():
            return import_gtfs_from_directory(path)
    return import_gtfs_from_csv(
        stops_csv=_SAMPLE_STOPS_CSV,
        routes_csv=_SAMPLE_ROUTES_CSV,
        trips_csv=_SAMPLE_TRIPS_CSV,
        stop_times_csv=_SAMPLE_STOP_TIMES_CSV,
    )


class GtfsTransitProvider(Provider):
    """GTFS / İETT sefer verisi üzerinden rota çevresindeki toplu taşıma seçeneklerini sunar."""

    name = "gtfs-iett"
    category: ProviderCategory = "transit"

    def __init__(self, dataset: GtfsDataset) -> None:
        self._dataset = dataset

    async def search(self, query: ExternalSearchQuery) -> list[ExternalOption]:
        results: list[ExternalOption] = []
        for stop in self._dataset.stops.values():
            dist = haversine_distance_m(query.lat, query.lng, stop.lat, stop.lng)
            if dist > query.radius_m:
                continue

            departures = self._dataset.departures_by_stop.get(stop.stop_id, [])
            if not departures:
                results.append(
                    ExternalOption(
                        id=f"transit-{stop.stop_id}",
                        category=self.category,
                        provider=self.name,
                        name=stop.stop_name,
                        lat=stop.lat,
                        lng=stop.lng,
                        distance_m=dist,
                        details={"stop_id": stop.stop_id, "agency": "İETT"},
                    )
                )
                continue

            for idx, dep in enumerate(departures):
                route = self._dataset.routes.get(dep.route_id)
                line_code = route.short_name if route else dep.route_id
                route_name = route.long_name if route else ""
                results.append(
                    ExternalOption(
                        id=f"transit-{stop.stop_id}-{line_code}-{idx}",
                        category=self.category,
                        provider=self.name,
                        name=f"{stop.stop_name} ({line_code})",
                        lat=stop.lat,
                        lng=stop.lng,
                        distance_m=dist,
                        details={
                            "stop_id": stop.stop_id,
                            "line_code": line_code,
                            "route_name": route_name,
                            "headsign": dep.headsign,
                            "next_departure": dep.departure_time[:5],
                            "agency": "İETT",
                        },
                    )
                )

        results.sort(key=lambda item: item.distance_m)
        return results
