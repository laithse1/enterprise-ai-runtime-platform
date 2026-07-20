from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import create_app
from app.api import routes_admin
from app.persistence.db import get_session
from app.persistence.models import ModelConfig, OnyxTenantConfig, Tenant
from app.persistence.repositories import ModelConfigRepository, OnyxTenantConfigRepository, TenantRepository


class FakeTenantRepository(TenantRepository):
    async def list_tenants(self) -> list[Tenant]:
        return [
            Tenant(
                id="tenant-a",
                name="Tenant A",
                is_active=True,
                created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            )
        ]

    async def get_tenant(self, tenant_id: str) -> Tenant | None:
        return Tenant(
            id=tenant_id,
            name="Tenant A",
            is_active=True,
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )

    async def upsert_tenant(self, tenant_id: str, name: str, is_active: bool = True) -> Tenant:
        return Tenant(
            id=tenant_id,
            name=name,
            is_active=is_active,
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )


class FakeModelConfigRepository(ModelConfigRepository):
    async def list_model_configs(self) -> list[ModelConfig]:
        return [
            ModelConfig(
                id="model-1",
                model="mock-chat",
                provider="mock",
                is_enabled=True,
                max_tokens_limit=8192,
                created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                updated_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            )
        ]


class FakeOnyxTenantConfigRepository(OnyxTenantConfigRepository):
    async def get_config(self, tenant_id: str) -> OnyxTenantConfig | None:
        return OnyxTenantConfig(
            tenant_id=tenant_id,
            base_url="http://onyx.local",
            api_key_secret_ref="env:ONYX_TENANT_A_API_KEY",
            document_sets_json='["platform","security"]',
            source_types_json='["github"]',
            deep_research_enabled=True,
            is_enabled=True,
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            updated_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )

    async def upsert_config(
        self,
        tenant_id: str,
        base_url: str | None,
        api_key_secret_ref: str | None,
        document_sets: list[str],
        source_types: list[str],
        deep_research_enabled: bool,
        is_enabled: bool,
    ) -> OnyxTenantConfig:
        return OnyxTenantConfig(
            tenant_id=tenant_id,
            base_url=base_url,
            api_key_secret_ref=api_key_secret_ref,
            document_sets_json='["platform"]',
            source_types_json='["github"]',
            deep_research_enabled=deep_research_enabled,
            is_enabled=is_enabled,
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            updated_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )


def make_client() -> TestClient:
    app = create_app()

    async def fake_session():
        yield object()

    app.dependency_overrides[get_session] = fake_session
    return TestClient(app)


def test_admin_requires_admin_api_key() -> None:
    client = make_client()

    response = client.get("/admin/tenants")

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "missing_admin_api_key"


def test_admin_rejects_invalid_admin_api_key() -> None:
    client = make_client()

    response = client.get("/admin/tenants", headers={"X-Admin-API-Key": "wrong"})

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "invalid_admin_api_key"


def test_admin_lists_tenants(monkeypatch) -> None:
    monkeypatch.setattr(routes_admin, "TenantRepository", FakeTenantRepository)
    client = make_client()

    response = client.get("/admin/tenants", headers={"X-Admin-API-Key": "local-admin-key"})

    assert response.status_code == 200
    assert response.json()[0]["id"] == "tenant-a"


def test_admin_upserts_tenant(monkeypatch) -> None:
    monkeypatch.setattr(routes_admin, "TenantRepository", FakeTenantRepository)
    client = make_client()

    response = client.put(
        "/admin/tenants/tenant-prod",
        headers={"X-Admin-API-Key": "local-admin-key"},
        json={"id": "tenant-prod", "name": "Production Tenant", "is_active": True},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Production Tenant"


def test_admin_lists_model_configs(monkeypatch) -> None:
    monkeypatch.setattr(routes_admin, "ModelConfigRepository", FakeModelConfigRepository)
    client = make_client()

    response = client.get("/admin/model-configs", headers={"X-Admin-API-Key": "local-admin-key"})

    assert response.status_code == 200
    assert response.json()[0]["model"] == "mock-chat"


def test_admin_gets_onyx_tenant_config(monkeypatch) -> None:
    monkeypatch.setattr(routes_admin, "TenantRepository", FakeTenantRepository)
    monkeypatch.setattr(routes_admin, "OnyxTenantConfigRepository", FakeOnyxTenantConfigRepository)
    client = make_client()

    response = client.get("/admin/tenants/tenant-a/onyx-config", headers={"X-Admin-API-Key": "local-admin-key"})

    assert response.status_code == 200
    body = response.json()
    assert body["tenant_id"] == "tenant-a"
    assert body["api_key_secret_ref"] == "env:ONYX_TENANT_A_API_KEY"
    assert body["has_secret_ref"] is True
    assert body["document_sets"] == ["platform", "security"]
    assert body["source_types"] == ["github"]


def test_admin_upserts_onyx_tenant_config(monkeypatch) -> None:
    monkeypatch.setattr(routes_admin, "TenantRepository", FakeTenantRepository)
    monkeypatch.setattr(routes_admin, "OnyxTenantConfigRepository", FakeOnyxTenantConfigRepository)
    client = make_client()

    response = client.put(
        "/admin/tenants/tenant-a/onyx-config",
        headers={"X-Admin-API-Key": "local-admin-key"},
        json={
            "base_url": "http://onyx.local",
            "api_key_secret_ref": "env:ONYX_TENANT_A_API_KEY",
            "document_sets": ["platform"],
            "source_types": ["github"],
            "deep_research_enabled": True,
            "is_enabled": True,
        },
    )

    assert response.status_code == 200
    assert response.json()["has_secret_ref"] is True
