#!/bin/sh

set -e
exec uv run hupper -m qgis_server_light.worker.redis \
  --redis-url "$QSL_REDIS_URL" \
  --svg-path "$QSL_SVG_PATH" \
  --data-root "$QSL_DATA_ROOT" \
  --log-level "$QSL_LOG_LEVEL" \
  ${QSL_ENGINE:+--engine "$QSL_ENGINE"} \
  ${QSL_RUNNER_PLUGINS:+--runner-plugins "$QSL_RUNNER_PLUGINS"} \
  ${QSL_PROCESS_ALLOWLIST:+--process-allowlist "$QSL_PROCESS_ALLOWLIST"} \
  ${QSL_PROCESS_INTERNAL_ALLOWLIST:+--process-internal-allowlist "$QSL_PROCESS_INTERNAL_ALLOWLIST"} \
  ${QSL_PROCESS_OUTPUT_DIR:+--process-output-dir "$QSL_PROCESS_OUTPUT_DIR"} \
  ${QSL_PROCESS_TIMEOUT:+--process-timeout "$QSL_PROCESS_TIMEOUT"} \
  ${QSL_PROCESS_MAX_OUTPUT_SIZE:+--process-max-output-size "$QSL_PROCESS_MAX_OUTPUT_SIZE"} \
  ${QSL_PROCESS_MAX_FEATURES:+--process-max-features "$QSL_PROCESS_MAX_FEATURES"}
