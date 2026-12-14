from db.base import Base
from db.database import engine
from scripts.seed_data import seed_database


def initialize_database():
    print("Checking database tables...")

    Base.metadata.create_all(
        bind=engine,
        checkfirst=True
    )

    print("Tables verified")

    seed_database()

    print("Initialization completed")


if __name__ == "__main__":
    initialize_database()