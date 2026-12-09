from collections.abc import Generator
import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_data_store, get_geocoding_provider_dep
from app.core.config import Settings
from app.core.rate_limit import get_login_rate_limiter
from app.main import create_app
from app.repositories.memory import (
    InMemoryBloodBankRepository,
    InMemoryBloodStockRepository,
    InMemoryDataStore,
    InMemoryStockUpdateLogRepository,
    InMemoryUserRepository,
)
from app.services.admin_service import AdminService
from app.services.geocoding import GeocodingProvider, GeocodingResult, NominatimGeocodingProvider
from app.services.search_service import SearchService
from app.services.stock_service import StockService


class FakeGeocodingProvider:
    """Deterministic test geocoder avoiding network access during API tests."""

    def __init__(self) -> None:
        self.mapping = {
            "pune": GeocodingResult(18.5204, 73.8567, "Pune, Maharashtra, India"),
            "411001": GeocodingResult(18.5204, 73.8567, "Pune 411001, India"),
            "mumbai": GeocodingResult(18.9388, 72.8354, "Mumbai, Maharashtra, India"),
            "remote town": GeocodingResult(34.1526, 77.5771, "Leh, Ladakh, India"),
        }

    def geocode(self, query: str) -> GeocodingResult:
        from app.core.exceptions import GeocodingUnavailableError, LocationNotFoundError

        key = " ".join(query.strip().lower().split())
        if key == "provider-down":
            raise GeocodingUnavailableError("Geocoding provider unavailable.")
        if key not in self.mapping:
            raise LocationNotFoundError(f"No match for '{query}'.")
        return self.mapping[key]


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> Generator[None, None, None]:
    get_login_rate_limiter().reset()
    yield
    get_login_rate_limiter().reset()


@pytest.fixture()
def isolated_store() -> InMemoryDataStore:
    store = InMemoryDataStore(seed_demo_data=True)
    return store


@pytest.fixture()
def bank_repo(isolated_store: InMemoryDataStore) -> InMemoryBloodBankRepository:
    return InMemoryBloodBankRepository(isolated_store)


@pytest.fixture()
def stock_repo(isolated_store: InMemoryDataStore) -> InMemoryBloodStockRepository:
    return InMemoryBloodStockRepository(isolated_store)


@pytest.fixture()
def user_repo(isolated_store: InMemoryDataStore) -> InMemoryUserRepository:
    return InMemoryUserRepository(isolated_store)


@pytest.fixture()
def log_repo(isolated_store: InMemoryDataStore) -> InMemoryStockUpdateLogRepository:
    return InMemoryStockUpdateLogRepository(isolated_store)


@pytest.fixture()
def fake_geocoder() -> FakeGeocodingProvider:
    return FakeGeocodingProvider()


@pytest.fixture()
def search_service(
    stock_repo: InMemoryBloodStockRepository,
    fake_geocoder: FakeGeocodingProvider,
) -> SearchService:
    return SearchService(stock_repo=stock_repo, geocoding_provider=fake_geocoder)


@pytest.fixture()
def stock_service(
    bank_repo: InMemoryBloodBankRepository,
    stock_repo: InMemoryBloodStockRepository,
    log_repo: InMemoryStockUpdateLogRepository,
    user_repo: InMemoryUserRepository,
) -> StockService:
    return StockService(
        bank_repo=bank_repo,
        stock_repo=stock_repo,
        log_repo=log_repo,
        user_repo=user_repo,
    )


@pytest.fixture()
def admin_service(
    bank_repo: InMemoryBloodBankRepository,
    user_repo: InMemoryUserRepository,
) -> AdminService:
    return AdminService(bank_repo=bank_repo, user_repo=user_repo)


@pytest.fixture()
def client(
    isolated_store: InMemoryDataStore,
    fake_geocoder: FakeGeocodingProvider,
) -> Generator[TestClient, None, None]:
    settings = Settings(
        APP_ENV="test",
        APP_DEBUG=False,
        REPOSITORY_BACKEND="memory",
        FRONTEND_ORIGINS="http://localhost:5173",
    )
    app = create_app(settings=settings)
    app.dependency_overrides[get_data_store] = lambda: isolated_store
    app.dependency_overrides[get_geocoding_provider_dep] = lambda: fake_geocoder
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def make_mock_nominatim(handler) -> NominatimGeocodingProvider:
    transport = httpx.MockTransport(handler)
    client = httpx.Client(transport=transport)
    return NominatimGeocodingProvider(
        user_agent="BloodBankFinderTest/1.0",
        country_code="in",
        timeout_seconds=5.0,
        cache_ttl_seconds=300,
        min_interval_seconds=0.0,
        http_client=client,
    )
