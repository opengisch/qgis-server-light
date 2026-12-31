#!/usr/bin/env bash

set -e

/app/.venv/bin/gunicorn flytower.exporter.api:app \
  --bind 0.0.0.0:5000 \
  --workers 2 \
  --access-logfile - \
  --error-logfile - \
  --no-control-socket \
  --timeout 30
