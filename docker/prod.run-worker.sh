#!/usr/bin/env bash

set -e

# with FLYTOWER_ONCE the worker exits after each job and the loop below starts a fresh one,
# inside the container: Docker and Kubernetes would apply their restart back-off to a
# container which exits after every job. A worker exiting with an error ends the script,
# so the restart policy of the container takes over.

# the signal goes to the script, the worker has to get it to unregister itself
trap 'kill -TERM "$worker_pid" 2>/dev/null; wait "$worker_pid"; exit 0' TERM INT

while true; do
  /app/.venv/bin/redis-worker \
    --redis-url "$FLYTOWER_REDIS_URL" \
    --svg-path /io/svg:/io/data \
    --data-root /io/data \
    --log-level "$FLYTOWER_LOG_LEVEL" \
    ${FLYTOWER_ONCE:+--once} \
    ${FLYTOWER_ENGINE:+--engine "$FLYTOWER_ENGINE"} \
    ${FLYTOWER_RUNNER_PLUGINS:+--runner-plugins "$FLYTOWER_RUNNER_PLUGINS"} \
    ${FLYTOWER_PROCESS_ALLOWLIST:+--process-allowlist "$FLYTOWER_PROCESS_ALLOWLIST"} \
    ${FLYTOWER_PROCESS_INTERNAL_ALLOWLIST:+--process-internal-allowlist "$FLYTOWER_PROCESS_INTERNAL_ALLOWLIST"} \
    ${FLYTOWER_PROCESS_OUTPUT_DIR:+--process-output-dir "$FLYTOWER_PROCESS_OUTPUT_DIR"} \
    ${FLYTOWER_PROCESS_TIMEOUT:+--process-timeout "$FLYTOWER_PROCESS_TIMEOUT"} \
    ${FLYTOWER_PROCESS_MAX_OUTPUT_SIZE:+--process-max-output-size "$FLYTOWER_PROCESS_MAX_OUTPUT_SIZE"} \
    ${FLYTOWER_PROCESS_MAX_FEATURES:+--process-max-features "$FLYTOWER_PROCESS_MAX_FEATURES"} &
  worker_pid=$!
  wait "$worker_pid"
done
