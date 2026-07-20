import pytest

from app.services.secret_resolver import SecretResolutionError, SecretResolver


def test_secret_resolver_reads_env_reference(monkeypatch) -> None:
    monkeypatch.setenv("ONYX_TENANT_A_API_KEY", "resolved-secret")

    assert SecretResolver().resolve("env:ONYX_TENANT_A_API_KEY") == "resolved-secret"


def test_secret_resolver_rejects_unsupported_reference() -> None:
    with pytest.raises(SecretResolutionError) as exc:
        SecretResolver().resolve("vault:prod/onyx/tenant-a")

    assert exc.value.code == "secret_ref_unsupported"


def test_secret_resolver_reports_missing_env_reference(monkeypatch) -> None:
    monkeypatch.delenv("ONYX_TENANT_A_API_KEY", raising=False)

    with pytest.raises(SecretResolutionError) as exc:
        SecretResolver().resolve("env:ONYX_TENANT_A_API_KEY")

    assert exc.value.code == "secret_ref_not_found"
