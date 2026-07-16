from app.core.config import Settings
from app.core.key_management import generate_api_key, hash_api_key, verify_api_key


def test_generate_api_key_uses_prefix() -> None:
    key = generate_api_key("ak")

    assert key.startswith("ak_")
    assert len(key) > 30


def test_hash_api_key_verifies_without_storing_plaintext() -> None:
    settings = Settings(api_key_secret="test-secret", api_key_hash_iterations=10000)
    api_key = "ak_test-key"

    stored_hash = hash_api_key(api_key, settings)

    assert api_key not in stored_hash
    assert verify_api_key(api_key, stored_hash, settings) is True
    assert verify_api_key("wrong", stored_hash, settings) is False
