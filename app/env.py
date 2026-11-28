"""Minimal .env loader for local development without extra dependencies."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile


def _parse_env_line(line: str) -> tuple[str, str] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#") or "=" not in stripped:
        return None

    key, value = stripped.split("=", 1)
    key = key.strip()
    value = value.strip()
    if not key:
        return None

    # Support optional single/double quoted values.
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        value = value[1:-1]
    return key, value


def _configure_google_credentials_from_env() -> None:
    """Build GOOGLE_APPLICATION_CREDENTIALS from explicit VERTEX_SA_* fields."""

    field_map = {
        "type": "VERTEX_SA_TYPE",
        "project_id": "VERTEX_SA_PROJECT_ID",
        "private_key_id": "VERTEX_SA_PRIVATE_KEY_ID",
        "private_key": "VERTEX_SA_PRIVATE_KEY",
        "client_email": "VERTEX_SA_CLIENT_EMAIL",
        "client_id": "VERTEX_SA_CLIENT_ID",
        "auth_uri": "VERTEX_SA_AUTH_URI",
        "token_uri": "VERTEX_SA_TOKEN_URI",
        "auth_provider_x509_cert_url": "VERTEX_SA_AUTH_PROVIDER_X509_CERT_URL",
        "client_x509_cert_url": "VERTEX_SA_CLIENT_X509_CERT_URL",
        "universe_domain": "VERTEX_SA_UNIVERSE_DOMAIN",
    }

    payload: dict[str, str] = {}
    for json_key, env_key in field_map.items():
        value = str(os.getenv(env_key) or "").strip()
        if value:
            payload[json_key] = value

    # Normalize common private-key format when value uses escaped newlines.
    if "private_key" in payload:
        payload["private_key"] = payload["private_key"].replace("\\n", "\n")

    required_fields = ["project_id", "private_key", "client_email", "client_id"]
    if not any(field in payload for field in required_fields):
        return

    payload.setdefault("type", "service_account")
    payload.setdefault("auth_uri", "https://accounts.google.com/o/oauth2/auth")
    payload.setdefault("token_uri", "https://oauth2.googleapis.com/token")
    payload.setdefault("auth_provider_x509_cert_url", "https://www.googleapis.com/oauth2/v1/certs")
    payload.setdefault("universe_domain", "googleapis.com")

    target_dir = Path(tempfile.gettempdir()) / "lab04-workbench"
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / "google_application_credentials.json"
    target_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(target_path)


def load_env_file(dotenv_path: Path | None = None) -> None:
    """Loads environment variables from .env file if present.

    Existing variables in process environment are preserved.
    """

    path = dotenv_path or Path(__file__).resolve().parents[1] / ".env"
    if path.exists() and path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            parsed = _parse_env_line(line)
            if parsed is None:
                continue
            key, value = parsed
            os.environ.setdefault(key, value)

    _configure_google_credentials_from_env()
