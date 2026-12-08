#!/bin/sh
set -eu

if [ -f /etc/secrets/streamlit.toml ]; then
    cp /etc/secrets/streamlit.toml /app/.streamlit/secrets.toml
fi

exec streamlit run app.py \
    --server.address=0.0.0.0 \
    --server.port="${PORT:-8501}" \
    --server.headless=true
