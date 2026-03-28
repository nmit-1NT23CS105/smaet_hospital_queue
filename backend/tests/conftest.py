import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ['DATABASE_URL'] = 'sqlite:///./backend/test_hospital_queue.db'
os.environ['ENABLE_DEMO_SEED'] = 'true'
os.environ['ENVIRONMENT'] = 'test'

from app.database.base import Base
from app.database.session import engine
from app.main import app


test_db = Path('backend/test_hospital_queue.db')


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if test_db.exists():
        test_db.unlink()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
