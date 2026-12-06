# macyun back end (API + back office). Build from the project root:  docker compose -f deploy/docker-compose.yml build
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PRICES_PATH=/srv/tools/prices.json
WORKDIR /srv/backend
# requirements.lock pins every package (and what they pull in) to exact versions and file hashes: a tampered or
# swapped package on PyPI fails the build instead of being installed. Regenerate after changing requirements.txt:
#   uv pip compile backend/requirements.txt --python-version 3.12 --generate-hashes --no-header -o backend/requirements.lock
COPY backend/requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY backend/ /srv/backend/
COPY tools/prices.json /srv/tools/prices.json
COPY tools/site.config.json /srv/tools/site.config.json
RUN useradd --system --home /srv minibay && chown -R minibay /srv
USER minibay
EXPOSE 8000
# Database migrations are not run here: deploy/deploy.sh backs the database up first, then runs them once
# (alembic upgrade head) before starting the new version. One worker: the background jobs (cancelling unpaid
# orders, serving pre-orders, sending mail) run inside this process.
# Caddy writes the access log with signed query strings removed.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers", "--forwarded-allow-ips=*", "--no-access-log"]
