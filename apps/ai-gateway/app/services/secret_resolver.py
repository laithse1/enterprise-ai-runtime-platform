import os


class SecretResolutionError(Exception):
    def __init__(self, message: str, code: str = "secret_resolution_failed") -> None:
        super().__init__(message)
        self.code = code


class SecretResolver:
    def resolve(self, secret_ref: str | None) -> str | None:
        if not secret_ref:
            return None
        if secret_ref.startswith("env:"):
            env_name = secret_ref.removeprefix("env:").strip()
            if not env_name:
                raise SecretResolutionError("Environment secret reference is empty.", code="secret_ref_invalid")
            value = os.getenv(env_name)
            if not value:
                raise SecretResolutionError(f"Secret reference {secret_ref} was not found.", code="secret_ref_not_found")
            return value
        raise SecretResolutionError(
            "Unsupported secret reference. Use env:VARIABLE_NAME for local development.",
            code="secret_ref_unsupported",
        )


def get_secret_resolver() -> SecretResolver:
    return SecretResolver()
