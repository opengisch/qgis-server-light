#!/bin/bash

uv sync --frozen --group dev
exec uv run exporter-api start \
  --data-root "$FLYTOWER_DATA_ROOT" \
  --host 0.0.0.0 \
  --port 5000 \
  --log-level $FLYTOWER_LOG_LEVEL
