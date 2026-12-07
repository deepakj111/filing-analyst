# One image for both services: the API (default command) and the Streamlit page.
# Data (the filings, their indexes, the XBRL facts store, the response cache) is
# mounted at run time, not baked in: it is several GB and changes with the corpus.
# The analyst set's own files (companies, questions, split) are small and copied in.
FROM python:3.11-slim

COPY --from=ghcr.io/astral-sh/uv:0.11.7 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app

# Dependencies first, in their own layer, so code changes don't reinstall them.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --extra ui --no-install-project
COPY src ./src
COPY evals/datasets ./evals/datasets
RUN uv sync --locked --no-dev --extra ui

RUN useradd --create-home --uid 1000 app
USER app
ENV PATH="/app/.venv/bin:$PATH" \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
EXPOSE 8000 8501
CMD ["uvicorn", "filing_analyst.api:app", "--host", "0.0.0.0", "--port", "8000"]
