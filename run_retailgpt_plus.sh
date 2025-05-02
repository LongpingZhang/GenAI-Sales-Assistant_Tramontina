#!/usr/bin/env bash
set -Eeuo pipefail

#———— Configuration ————#
: "${OPENAI_API_KEY:?Please export OPENAI_API_KEY first}"
# Uncomment if you use Azure OpenAI
# export AZURE_OPENAI_API_KEY="..."
# export AZURE_RESOURCE="my‑resource"
# export AZURE_API_VERSION="2024‑05‑01"

#———— Services ————#
# 1. Redis (DETACHED)
if ! docker compose ps | grep -q database; then
  docker compose up -d database
fi

# 2. Rasa NLU + Core API
(
  cd retailGPT/rasa_chatbot
  poetry install --sync
  poetry run rasa train --quiet
  poetry run rasa run --enable-api --cors "*"
) &

# 3. Custom actions / RAG server
(
  cd retailGPT/actions_server
  poetry install --sync
  poetry run python -m rasa_sdk --actions actions
) &

# 4. Optional Streamlit demo
if [[ "${1:-}" != "--no-ui" ]]; then
  (
    cd chat_interface
    poetry install --sync
    cd src && poetry run streamlit run app.py
  ) &
fi

echo "RetailGPT services are starting..."
wait
