from alembic import context
from app.db import Base, engine
import app.models

def offline():
    context.configure(url=engine.url.render_as_string(hide_password=False), target_metadata=Base.metadata,literal_binds=True)
    with context.begin_transaction(): context.run_migrations()

def online():
    with engine.connect() as con:
        context.configure(connection=con,target_metadata=Base.metadata,compare_type=True)
        with context.begin_transaction(): context.run_migrations()

if context.is_offline_mode(): offline()
else: online()
