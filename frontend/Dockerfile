# TechLearn frontend: Vue SPA built with Vite, served by nginx.
#
# Build context is ./frontend. The nginx config and the API contract come from
# named contexts, so the image carries the exact config it was tested with and
# the reference of the contract it was built from (docs/api/REFERENCE.md, 6):
#   docker build --build-context nginx=./nginx --build-context apidocs=./docs/api \
#     -t techlearn-frontend ./frontend
# (docker-compose.prod.yml and the release workflow pass it for you.)

FROM node:26-alpine AS build
WORKDIR /app

COPY package.json package-lock.json .npmrc ./
RUN npm ci --no-audit --no-fund

COPY . .
# Type-check + build: the image cannot be produced from code that fails vue-tsc.
# API_DOCS_DIR: the contract the pages under /developers/api/ are made from.
COPY --from=apidocs . /apidocs
RUN API_DOCS_DIR=/apidocs npm run build


FROM nginx:1.31-alpine
# Take Alpine's security fixes that came out after the base image was built,
# so the image scan (scripts/ci/scan-images.sh) sees a current system.
RUN apk upgrade --no-cache
COPY --from=nginx nginx.conf /etc/nginx/nginx.conf
COPY --from=build /app/dist /usr/share/nginx/html
# /version.json names the commit the site runs, so the release workflow and the
# server can see that a deploy arrived (ADR-0032). Last, so that a new commit
# doesn't rebuild the layers above.
ARG GIT_SHA=unknown
RUN printf '{"commit":"%s"}\n' "$GIT_SHA" > /usr/share/nginx/html/version.json

HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -q -O /dev/null http://127.0.0.1/healthz || exit 1
