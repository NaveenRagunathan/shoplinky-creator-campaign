from sqlmodel import Session, select

from app.db.session import create_db_and_tables, engine
from app.models import Creator
from app.services.seed.generator import seed_creators_if_needed


def test_seed_creates_creators():
    create_db_and_tables()
    seed_creators_if_needed()
    with Session(engine) as session:
        creators = session.exec(select(Creator)).all()
        assert len(creators) >= 500

