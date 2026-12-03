import os

# Safe defaults so tests run without a .env file. Real values come from .env.
os.environ.setdefault("SECRET_KEY", "test-secret-key")
# Throwaway key, tests only (32 bytes, url-safe base64).
os.environ.setdefault("FIELD_ENCRYPTION_KEY", "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=")
