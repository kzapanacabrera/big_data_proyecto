FROM python:3.12-slim
WORKDIR /app
COPY academico/requirements-kafka.txt .
RUN pip install --no-cache-dir -r requirements-kafka.txt
COPY academico/kafka_eventos.py .
ENTRYPOINT ["python", "/app/kafka_eventos.py"]
