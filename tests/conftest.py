import os

# Must be set BEFORE the app is imported (the engine is created at import time).
os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg2://user:password@localhost:5432/test"
)
os.environ.setdefault(
    "JWT_SECRET_KEY", "test-secret-key-do-not-use-in-production-32bytes"
)
