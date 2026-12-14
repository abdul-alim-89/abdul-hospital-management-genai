from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from core.config import settings

# url = settings.database_url
database_url = URL.create(
    drivername="postgresql+psycopg2",
    username=settings.postgres_user,
    password=settings.postgres_password.get_secret_value(),
    host=settings.postgres_host,
    port=settings.postgres_port,
    database=settings.postgres_db
)

engine = create_engine(database_url,
                       pool_size=10,
                       max_overflow=5,
                       pool_pre_ping=True,
                       echo=False)

SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        #print("start")
        yield db
    finally:
        #print("test")
        db.close()

