# MiniBay back end (API + back office). Build from the project root:  docker compose -f deploy/docker-compose.yml build
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PRICES_PATH=/srv/tools/prices.json
WORKDIR /srv/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ /srv/backend/
COPY tools/prices.json /srv/tools/prices.json
RUN useradd --system --home /srv minibay && chown -R minibay /srv
USER minibay
EXPOSE 8000
# Database migrations run on every start; they are no-ops when nothing changed. One worker: the background
# jobs (cancelling unpaid orders, serving pre-orders, sending mail) run inside this process.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --proxy-headers --forwarded-allow-ips='*'"]
