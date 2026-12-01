#!/usr/bin/env bash
set -euo pipefail
: "${SUPERSET_SECRET_KEY:?Falta la clave de Superset}"
: "${SUPERSET_PASSWORD:?Falta la contraseña de Superset}"
superset db upgrade
superset init
/app/.venv/bin/python - <<'PY'
import os

from superset import security_manager
from superset.app import create_app

with create_app().app_context():
    if not security_manager.find_user(username="academico"):
        security_manager.add_user(
            username="academico", first_name="Sistema", last_name="Académico",
            email="academico@example.invalid", role=security_manager.find_role("Admin"),
            password=os.environ["SUPERSET_PASSWORD"],
        )
PY
exec gunicorn --bind 0.0.0.0:8088 --workers 1 --threads 4 --timeout 90 'superset.app:create_app()'
