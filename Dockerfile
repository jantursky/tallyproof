FROM node:26-slim AS web
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.13.10 AS uv

FROM python:3.14-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never UV_COMPILE_BYTECODE=1
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
RUN uv sync --locked --no-dev --no-editable --extra server
COPY --from=web /app/web/dist ./web
RUN useradd --system tallyproof && mkdir /data && chown tallyproof /data
USER tallyproof
VOLUME /data
EXPOSE 8000
CMD ["/app/.venv/bin/tallyproof", "serve", "--host", "0.0.0.0", "--db", "/data/review.db", "--web", "/app/web"]
