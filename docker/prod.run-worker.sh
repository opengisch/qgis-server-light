#!/usr/bin/env bash

set -e

# with QSL_ONCE the worker exits after each job and the loop below starts a fresh one,
# inside the container: Docker and Kubernetes would apply their restart back-off to a
# container which exits after every job. A worker exiting with an error ends the script,
# so the restart policy of the container takes over.

# the signal goes to the script, the worker has to get it to unregister itself
trap 'kill -TERM "$worker_pid" 2>/dev/null; wait "$worker_pid"; exit 0' TERM INT

while true; do
  /app/.venv/bin/redis-worker \
    --redis-url "$QSL_REDIS_URL" \
    --svg-path /io/svg:/io/data \
    --data-root /io/data \
    --log-level "$QSL_LOG_LEVEL" \
    ${QSL_ONCE:+--once} \
    ${QSL_ENGINE:+--engine "$QSL_ENGINE"} \
    ${QSL_RUNNER_PLUGINS:+--runner-plugins "$QSL_RUNNER_PLUGINS"} \
    ${QSL_PROCESS_ALLOWLIST:+--process-allowlist "$QSL_PROCESS_ALLOWLIST"} \
    ${QSL_PROCESS_INTERNAL_ALLOWLIST:+--process-internal-allowlist "$QSL_PROCESS_INTERNAL_ALLOWLIST"} \
    ${QSL_PROCESS_OUTPUT_DIR:+--process-output-dir "$QSL_PROCESS_OUTPUT_DIR"} \
    ${QSL_PROCESS_TIMEOUT:+--process-timeout "$QSL_PROCESS_TIMEOUT"} \
    ${QSL_PROCESS_MAX_OUTPUT_SIZE:+--process-max-output-size "$QSL_PROCESS_MAX_OUTPUT_SIZE"} \
    ${QSL_PROCESS_MAX_FEATURES:+--process-max-features "$QSL_PROCESS_MAX_FEATURES"} &
  worker_pid=$!
  wait "$worker_pid"
done
