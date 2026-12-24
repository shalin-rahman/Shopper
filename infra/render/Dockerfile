# One container for Render: nginx serves the web app and passes /api/ to the API.
# Build from the repository root: docker build -f infra/render/Dockerfile .
FROM node:20-alpine AS web
WORKDIR /app
COPY apps/shopper-web/package.json apps/shopper-web/package-lock.json ./
RUN npm ci
COPY apps/shopper-web/ .
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx-light fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

# Same folders as the repository: the API looks for database/ next to apps/.
WORKDIR /srv/apps/api
COPY apps/api/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY apps/api/ ./
COPY database/ /srv/database/
COPY infra/render/start.py infra/render/nginx.conf /srv/render/
COPY --from=web /app/dist/shopper-web/browser /srv/web

EXPOSE 10000
CMD ["python", "/srv/render/start.py"]
