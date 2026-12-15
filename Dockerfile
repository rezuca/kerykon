FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir httpx
ENV KERYKON_GATEWAY_HOST=0.0.0.0 KERYKON_GATEWAY_PORT=18789
EXPOSE 18789
CMD ["python3", "-m", "kerykon.cli", "gateway"]
