from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


@pytest.fixture()
def test_client(tmp_path: Path):
    db_path = (tmp_path / "test_neuroroute.db").as_posix()
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
    os.environ["UPLOAD_DIR"] = str(tmp_path / "uploads")
    os.environ["JWT_SECRET_KEY"] = "test-suite-jwt-secret-key-32-bytes-ok"
    os.environ["NEUROROUTE_PROVIDER_MODE"] = "mock"
    os.environ["DEFAULT_ADMIN_EMAIL"] = "admin@test.local"
    os.environ["DEFAULT_ADMIN_PASSWORD"] = "TestAdminPass123!"

    from app.config import get_settings

    get_settings.cache_clear()
    from app.db.session import get_engine, reconfigure_database

    reconfigure_database(f"sqlite:///{db_path}")
    from app.main import create_app

    app = create_app()
    from fastapi.testclient import TestClient

    with TestClient(app) as client:
        yield client

    get_engine().dispose()
