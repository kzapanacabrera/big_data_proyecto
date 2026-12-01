FROM apache/superset:5.0.0
USER root
RUN uv pip install --python /app/.venv/bin/python trino==0.336.0
USER superset
