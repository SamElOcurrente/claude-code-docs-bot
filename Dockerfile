FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && npm install -g @anthropic-ai/claude-code
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
RUN useradd -m bot
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY workspace ./workspace
RUN uv venv /opt/venv && VIRTUAL_ENV=/opt/venv uv pip install . && chown -R bot /app
ENV PATH=/opt/venv/bin:$PATH DOCS_DIR=/docs
USER bot
CMD ["docsbot"]
