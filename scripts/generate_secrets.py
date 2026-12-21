#!/usr/bin/env python3
"""Print independent values suitable for the local .env file."""
import secrets

print(f"POSTGRES_PASSWORD={secrets.token_urlsafe(32)}")
print(f"MINIO_ROOT_USER=library-{secrets.token_hex(5)}")
print(f"MINIO_ROOT_PASSWORD={secrets.token_urlsafe(32)}")
print(f"KEYCLOAK_ADMIN_PASSWORD={secrets.token_urlsafe(32)}")
