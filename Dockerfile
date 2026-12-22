# Two targets from one build:
# - `app` (the default, used by compose): the API or the Streamlit page, with data/ mounted;
# - `demo` (the public demo, D-053): both processes and the replay bundle in one image.
FROM python:3.11-slim@sha256:d53230baf257e695b3d3096b8bfe47bb24ebde171eb74b9d3c5164cf017849cf AS base

COPY --from=ghcr.io/astral-sh/uv:0.11.7 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
RUN useradd --create-home --uid 1000 app

# Dependencies first, in their own layer, so code changes don't reinstall them.
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --locked --no-dev --extra ui --no-install-project
COPY src ./src
COPY evals/datasets ./evals/datasets
RUN uv sync --locked --no-dev --extra ui

ENV PATH="/app/.venv/bin:$PATH" \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

FROM base AS demo
COPY evals/replay_bundle.json ./evals/
RUN mkdir data && chown app data
USER app
RUN python -m filing_analyst.evals.replay_bundle fetch
COPY deploy/start.sh ./deploy/
# Replay is set here, not only at deploy time: the code's default is live mode.
ENV FILING_ANALYST_API_OFFLINE=true \
    FILING_ANALYST_API_NAMESPACE=answers:analyst_test:agent_verify:r0 \
    OPENBLAS_NUM_THREADS=1
EXPOSE 8080
CMD ["./deploy/start.sh"]

FROM base AS app
USER app
EXPOSE 8000 8501
CMD ["uvicorn", "filing_analyst.api:app", "--host", "0.0.0.0", "--port", "8000"]
