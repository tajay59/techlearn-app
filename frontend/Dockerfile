# TechLearn frontend: Vue SPA built with Vite, served by nginx.
#
# Build context is ./frontend; the nginx config comes from a second named
# context so the image carries the exact config it was tested with:
#   docker build --build-context nginx=./nginx -t techlearn-frontend ./frontend
# (docker-compose.prod.yml and the release workflow pass it for you.)

FROM node:26-alpine AS build
WORKDIR /app

COPY package.json package-lock.json .npmrc ./
RUN npm ci --no-audit --no-fund

COPY . .
# Optional, baked in at build time (Vite inlines VITE_* variables).
ARG VITE_SENTRY_DSN=""
ENV VITE_SENTRY_DSN=${VITE_SENTRY_DSN}
# Type-check + build: the image cannot be produced from code that fails vue-tsc.
RUN npm run build


FROM nginx:1.31-alpine
# Take Alpine's security fixes that came out after the base image was built,
# so the image scan (scripts/ci/scan-images.sh) sees a current system.
RUN apk upgrade --no-cache
COPY --from=nginx nginx.conf /etc/nginx/nginx.conf
COPY --from=build /app/dist /usr/share/nginx/html

HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -q -O /dev/null http://127.0.0.1/healthz || exit 1
