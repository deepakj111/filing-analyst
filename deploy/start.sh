#!/bin/sh
# The public demo in one container: the API on localhost, Streamlit on $PORT. Streamlit starts
# once the API answers, and the container stops if either process does.
set -eu
uvicorn filing_analyst.api:app --host 127.0.0.1 --port 8000 &
api=$!
until python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health')" 2>/dev/null
do
  kill -0 "$api" || exit 1
  sleep 0.5
done
streamlit run src/filing_analyst/ui.py --server.address=0.0.0.0 --server.port="${PORT:-8080}" \
  --server.headless=true &
ui=$!
trap 'kill "$api" "$ui"' TERM INT
while kill -0 "$api" 2>/dev/null && kill -0 "$ui" 2>/dev/null; do sleep 2; done
exit 1
