from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from core.config import settings
from core.deps import get_current_user
from core.security import hash_password
from db.base import Base
from db.database import get_db
from main import app
from models.address import Country, State

# from models.appointments import Appointments
from models.roles import Role
from models.users import User

# url = settings.database_url
TEST_DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=settings.postgres_user,
    password=settings.postgres_password.get_secret_value(),
    host=settings.postgres_host,
    port=settings.postgres_port,
    database=settings.test_database_name
)

if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is not configured")

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
)

# Basic safety guard: use a dedicated test database.
# if test_engine.url.database != "test_hospital_db2":
#     test_engine.dispose()
#     raise RuntimeError(
#         "Refusing to run tests: expected hospital_test_db2"
#     )

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False,
)


@pytest.fixture(scope="session", autouse=True)
def create_test_tables():
    # Only for a dedicated, disposable test database.
    Base.metadata.create_all(bind=test_engine)
    #print(Base.metadata.tables.keys())

    yield

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture
def test_db_session(create_test_tables):
    connection = test_engine.connect()
    transaction = connection.begin()

    db = TestingSessionLocal(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield db
    finally:
        db.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(test_db_session):
    def override_get_db():
        yield test_db_session

    # Preserve any pre-existing override.
    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override

@pytest.fixture
def admin_role(test_db_session):
    role = Role(name="admin")
    test_db_session.add(role)
    test_db_session.commit()
    test_db_session.refresh(role)
    return role

@pytest.fixture
def receptionist_role(test_db_session):
    role = Role(name="receptionist")
    test_db_session.add(role)
    test_db_session.commit()
    test_db_session.refresh(role)
    return role

@pytest.fixture
def fake_admin_user(admin_role):
    return SimpleNamespace(
            id=1,
            first_name="Test",
            last_name="admin",
            phone_number="8574859659",
            email="admin@gmail.com",
            password="admin@@1234",
            role=SimpleNamespace(id=admin_role.id, name=admin_role.name)
        )

@pytest.fixture
def fake_receptionist_user(receptionist_role):
    return SimpleNamespace(
        id=1,
        first_name="Test",
        last_name="Recp",
        phone_number="8574962632",
        email="admin@gmail.com",
        password="admin@@1234",
        role=SimpleNamespace(id=receptionist_role.id, name=receptionist_role.name)
    )

@pytest.fixture
def admin_client(client, fake_admin_user):
    app.dependency_overrides[get_current_user] = (
        lambda: fake_admin_user
    )
    try:
        yield client
    finally:
        app.dependency_overrides.pop(get_current_user, None)

@pytest.fixture
def receptionist_client(client, fake_receptionist_user):
    app.dependency_overrides[get_current_user] = (
        lambda: fake_receptionist_user
    )
    try:
        yield client
    finally:
        app.dependency_overrides.pop(get_current_user, None)

@pytest.fixture
def add_country_and_state(test_db_session):
    country = Country(name="India", code="IN")
    test_db_session.add(country)
    test_db_session.flush()
    state = State(country_id=country.id, name="Madhya Pradesh", code="MP")
    test_db_session.add(state)
    test_db_session.commit()

    return country, state

@pytest.fixture
def test_user(test_db_session, admin_role):
    user = User(
        first_name="Test",
        last_name="Admin",
        phone_number="5241526326",
        email="user@gmail.com",
        password=hash_password("user@123456"),
        role_id=admin_role.id,
        is_active=True
    )
    test_db_session.add(user)
    test_db_session.commit()
    test_db_session.refresh(user)
    return user
