import os
import tempfile
from pathlib import Path

# Dedicated disposable DB, even when local .env is configured.
tmp=tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"]="sqlite:///"+str(Path(tmp.name)/"tests.sqlite3")
os.environ["JWT_SECRET"]="test-only-generated-secret-not-for-deployment-0123456789"
os.environ["LOCAL_DEV"]="true"
