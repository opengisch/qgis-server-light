#!/bin/sh

set -e
exec uv run hupper -m flytower.worker.redis \
  --redis-url "$FLYTOWER_REDIS_URL" \
  --svg-path "$FLYTOWER_SVG_PATH" \
  --data-root "$FLYTOWER_DATA_ROOT" \
  --log-level "$FLYTOWER_LOG_LEVEL" \
  ${FLYTOWER_ENGINE:+--engine "$FLYTOWER_ENGINE"} \
  ${FLYTOWER_RUNNER_PLUGINS:+--runner-plugins "$FLYTOWER_RUNNER_PLUGINS"} \
  ${FLYTOWER_PROCESS_ALLOWLIST:+--process-allowlist "$FLYTOWER_PROCESS_ALLOWLIST"} \
  ${FLYTOWER_PROCESS_INTERNAL_ALLOWLIST:+--process-internal-allowlist "$FLYTOWER_PROCESS_INTERNAL_ALLOWLIST"} \
  ${FLYTOWER_PROCESS_OUTPUT_DIR:+--process-output-dir "$FLYTOWER_PROCESS_OUTPUT_DIR"} \
  ${FLYTOWER_PROCESS_TIMEOUT:+--process-timeout "$FLYTOWER_PROCESS_TIMEOUT"} \
  ${FLYTOWER_PROCESS_MAX_OUTPUT_SIZE:+--process-max-output-size "$FLYTOWER_PROCESS_MAX_OUTPUT_SIZE"} \
  ${FLYTOWER_PROCESS_MAX_FEATURES:+--process-max-features "$FLYTOWER_PROCESS_MAX_FEATURES"}
