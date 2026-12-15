FROM python:3.12-slim
RUN pip install --no-cache-dir \
    opentelemetry-api==1.46.1 opentelemetry-sdk==1.46.1 \
    opentelemetry-exporter-otlp-proto-grpc==1.46.1 opentelemetry-exporter-otlp-proto-common==1.46.1 \
    opentelemetry-proto==1.46.1 grpcio==1.86.1
COPY app.py /app.py
CMD ["python", "-u", "/app.py"]
