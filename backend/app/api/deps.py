import secrets
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.cookies import ACCESS_COOKIE_NAME, CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.core.config import get_settings
from app.db.session import get_session
from app.integrations.base import Provider
from app.integrations.car_rental import HttpCarRentalProvider, MockCarRentalProvider
from app.integrations.gtfs import GtfsTransitProvider, load_default_gtfs_dataset
from app.integrations.hotels import HttpHotelProvider, MockHotelProvider
from app.integrations.resilience import CircuitBreaker
from app.integrations.service import ExternalIntegrationsService
from app.models.user import User
from app.repositories.audio_guide_repository import AudioGuideRepository
from app.repositories.auth_store import RedisAuthStore
from app.repositories.poi_repository import PoiRepository
from app.repositories.route_repository import RouteRepository
from app.repositories.user_repository import UserRepository
from app.schemas.integrations import ProviderCategory
from app.services.audio_guide_service import AudioGuideService, TaskDispatcher
from app.services.auth_service import AuthService
from app.services.corridor_service import CorridorPoiService
from app.services.errors import CsrfError
from app.services.osrm import OsrmClient
from app.services.rate_limit import RateLimiter
from app.services.route_planner import RoutePlanner
from app.services.route_service import RouteService
from app.services.storage import S3AudioStorage
from app.workers.tasks import dispatch_audio_generation


def get_auth_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthService:
    return AuthService(
        users=UserRepository(session),
        session=session,
        store=RedisAuthStore(request.app.state.redis),
        settings=get_settings(),
    )


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def get_rate_limiter(request: Request) -> RateLimiter:
    return RateLimiter(RedisAuthStore(request.app.state.redis))


def get_route_planner(request: Request) -> RoutePlanner:
    settings = get_settings()
    osrm = OsrmClient(request.app.state.http, settings.osrm_base_url)
    return RoutePlanner(osrm=osrm, redis=request.app.state.redis, settings=settings)


def get_route_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    planner: Annotated[RoutePlanner, Depends(get_route_planner)],
) -> RouteService:
    return RouteService(repository=RouteRepository(session), session=session, planner=planner)


def get_corridor_service(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CorridorPoiService:
    return CorridorPoiService(
        routes=RouteRepository(session),
        pois=PoiRepository(session),
        redis=request.app.state.redis,
        settings=get_settings(),
    )


def get_audio_guide_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AudioGuideService:
    settings = get_settings()
    return AudioGuideService(
        guides=AudioGuideRepository(session),
        pois=PoiRepository(session),
        session=session,
        storage=S3AudioStorage(settings),
        settings=settings,
    )


def get_audio_task_dispatcher() -> TaskDispatcher:
    return dispatch_audio_generation


def get_integrations_service(request: Request) -> ExternalIntegrationsService:
    settings = get_settings()
    http = request.app.state.http

    hotel_provider: Provider = (
        HttpHotelProvider(
            http,
            base_url=settings.hotel_api_url,
            api_key=settings.hotel_api_key,
        )
        if settings.hotel_provider == "http"
        else MockHotelProvider()
    )
    car_rental_provider: Provider = (
        HttpCarRentalProvider(
            http,
            base_url=settings.car_rental_api_url,
            api_key=settings.car_rental_api_key,
        )
        if settings.car_rental_provider == "http"
        else MockCarRentalProvider()
    )

    gtfs_dataset = getattr(request.app.state, "gtfs_dataset", None)
    if gtfs_dataset is None:
        gtfs_dataset = load_default_gtfs_dataset(settings.gtfs_data_dir)
        request.app.state.gtfs_dataset = gtfs_dataset

    breakers: dict[ProviderCategory, CircuitBreaker] | None = getattr(
        request.app.state, "integration_breakers", None
    )
    if breakers is None:
        breakers = {
            category: CircuitBreaker(
                failure_threshold=settings.external_cb_failure_threshold,
                recovery_seconds=settings.external_cb_recovery_seconds,
            )
            for category in ("hotel", "car_rental", "transit")
        }
        request.app.state.integration_breakers = breakers

    return ExternalIntegrationsService(
        providers={
            "hotel": hotel_provider,
            "car_rental": car_rental_provider,
            "transit": GtfsTransitProvider(gtfs_dataset),
        },
        breakers=breakers,
        redis=request.app.state.redis,
        settings=settings,
    )


RateLimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]
RoutePlannerDep = Annotated[RoutePlanner, Depends(get_route_planner)]
RouteServiceDep = Annotated[RouteService, Depends(get_route_service)]
CorridorServiceDep = Annotated[CorridorPoiService, Depends(get_corridor_service)]
AudioGuideServiceDep = Annotated[AudioGuideService, Depends(get_audio_guide_service)]
AudioTaskDispatcherDep = Annotated[TaskDispatcher, Depends(get_audio_task_dispatcher)]
IntegrationsServiceDep = Annotated[ExternalIntegrationsService, Depends(get_integrations_service)]


def get_client_ip(request: Request) -> str:
    # Ters vekil (Nginx) arkasında X-Forwarded-For güvenilir proxy listesiyle işlenecek (Faz 9).
    return request.client.host if request.client else "unknown"


def require_csrf(request: Request) -> None:
    """Double-submit doğrulaması: çerez ile `X-CSRF-Token` başlığı birebir eşleşmelidir."""
    cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
    header_token = request.headers.get(CSRF_HEADER_NAME)
    if not cookie_token or not header_token:
        raise CsrfError
    # compare_digest için bayta çevrilir: başlıkta ASCII dışı karakter TypeError üretmez.
    if not secrets.compare_digest(cookie_token.encode(), header_token.encode()):
        raise CsrfError


async def get_current_user(request: Request, service: AuthServiceDep) -> User:
    return await service.get_current_user(request.cookies.get(ACCESS_COOKIE_NAME))
