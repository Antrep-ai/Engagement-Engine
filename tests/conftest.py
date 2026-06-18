import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base, get_db
from main import app

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

from models import SystemSetting
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

# Seed default settings in test database
db = TestingSessionLocal()
try:
    db.add(SystemSetting(
        key="auto_send",
        value="false",
        description="Toggle auto-send for campaign and follow-up outreach messages."
    ))
    db.commit()
finally:
    db.close()


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(scope="module")
def test_client():
    return client
