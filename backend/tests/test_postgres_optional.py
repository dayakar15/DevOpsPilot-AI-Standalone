"""Run only against an explicitly designated, migrated disposable PostgreSQL database."""
import os
import uuid
import pytest
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import Session
from app.models import User, Project, Member

def test_postgres_transaction():
    url=os.getenv("DEVOPSPILOT_TEST_POSTGRES_URL")
    if not url: pytest.skip("Disposable PostgreSQL URL not supplied")
    engine=create_engine(url,pool_pre_ping=True)
    try:
        assert engine.dialect.name=="postgresql"
        assert {"users","projects","project_members","alembic_version"}.issubset(inspect(engine).get_table_names())
        with Session(engine) as s:
            u=User(email=f"{uuid.uuid4().hex}@example.test",full_name="Postgres test",password_hash="TEST ONLY")
            s.add(u);s.flush()
            p=Project(name="Temporary test",owner_id=u.id);s.add(p);s.flush()
            s.add(Member(project_id=p.id,user_id=u.id,role="admin"));s.flush()
            assert s.execute(text("select count(*) from project_members where project_id=:id"),{"id":p.id}).scalar_one()==1
            s.rollback()
    finally: engine.dispose()
