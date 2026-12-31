
In order to run the worker you can start it with its CLI command inside the container (see
[Docker-DEV](usage.worker.docker.md)).

```shell
docker compose run --rm --entrypoint bash worker -c "uv run python -m flytower.worker.redis --redis-url <your-redis-host> --svg-path <svg-paths> --data-root <data-path> --log-level <log-level>"
```

The engine the worker boots with (`--engine`, env `FLYTOWER_ENGINE` in the docker boot scripts) decides how it
delivers the results and on which queue it listens:

- `publish` (default) listens on `jobs`. The worker publishes the result to the waiting dispatcher, the job is
  removed from redis afterwards. This is what the map related jobs need.
- `state` listens on `jobs:process`. The worker keeps the status and the result in the job hash, so they can be
  read at any time until the hash expires (24 hours after submit and again after the job finished). While the job
  runs, the worker writes the progress in percent into the hash, as far as the QGIS algorithm reports one. This
  is what processes need.

The runner plugins the worker boots with (`--runner-plugins`, env `FLYTOWER_RUNNER_PLUGINS`) decide which jobs it
solves. By default it boots with the map related runners. A worker serving processes boots with the state engine
and the process runner only, so long-running processes never block map rendering:

```shell
docker compose run --rm --entrypoint bash worker -c "uv run python -m flytower.worker.redis --redis-url <your-redis-host> --svg-path <svg-paths> --data-root <data-path> --log-level <log-level> --engine state --runner-plugins flytower.worker.runner.process.ProcessRunner"
```

Which QGIS algorithms a process worker serves is limited by `--process-allowlist` (`,`-separated algorithm ids,
env `FLYTOWER_PROCESS_ALLOWLIST` in the docker boot scripts). Only a worker booted with the process runner loads the
algorithms, the ones of the native provider of QGIS (ids starting with `native:`). An algorithm of the allowlist
which the worker can't serve is skipped and logged: one with a parameter type Flytower doesn't support
yet, or one which needs a QGIS project. An id QGIS doesn't know stops the worker on boot.

`--process-internal-allowlist` (env `FLYTOWER_PROCESS_INTERNAL_ALLOWLIST`) names algorithms which are served for the
application using Flytower itself. Their descriptions are marked `internal`, the application runs them
but must not publish them to its users.

On boot the worker describes its processes once (inputs, outputs and the schema of their values, shaped along
OGC API - Processes) and writes the descriptions into its own hash in redis, field `processes` (see
[Heartbeat](usage.worker.heartbeat.md)). They come and go with the worker: after the allowlist was changed, a
restart of the worker is all it takes. If redis loses them, the next heartbeat writes them again.

The file outputs of the processes are written by the worker itself, the client can't choose where they go. Every
job writes into its own dir `{process-output-dir}/{job_id}`, each file is named after its output
(e.g. `OUTPUT.geojson`). The client chooses the format of each file output among the media types the process
description offers for it (vector layers: GeoJSON, GeoPackage, FlatGeobuf; raster layers: GeoTIFF; reports: HTML),
without a
choice the first one is used. Vector layers default to GeoJSON because it takes any data: a GeoPackage takes an
input attribute `fid` as its feature id and the job fails if its values are not unique, FlatGeobuf refuses
features without geometry. The dir is set by
`--process-output-dir` (env `FLYTOWER_PROCESS_OUTPUT_DIR` in the docker boot scripts, default `/io/process_output`).
If a job fails, its dir is removed, so only succeeded jobs leave files behind. Outputs which are not written to a
file (e.g. numbers or strings) are part of the result directly.

### Limits of a process job

A process worker watches every job it runs and cancels it when one of these limits is reached. `0` switches a
limit off. Map related jobs are not limited.

| Option                      | Env in the docker boot scripts | What it limits                                                         | Default   |
|-----------------------------|--------------------------------|------------------------------------------------------------------------|-----------|
| `--process-timeout`         | `FLYTOWER_PROCESS_TIMEOUT`          | Seconds a job may run.                                                 | `3600`    |
| `--process-max-output-size` | `FLYTOWER_PROCESS_MAX_OUTPUT_SIZE`  | Megabytes a job may write into its dir `{process-output-dir}/{job_id}`. | `1024`    |
| `--process-max-features`    | `FLYTOWER_PROCESS_MAX_FEATURES`     | Features a vector layer input may have, checked before the job starts. | `1000000` |

A job stopped by a limit fails with the reason as message. Next to the limits the worker looks for the cancel
flag a dispatcher sets when it dismisses a running job (see [Interface](usage.interface.md)), such a job finishes
as `dismissed`. In both cases its dir is removed. The worker looks at the job once per second.

A QGIS algorithm stops when it notices the cancel, most of them check it per feature. One which doesn't stop
within 30 seconds keeps the worker busy without end, so the worker gives up on it: it finishes the job as failed
or dismissed, removes its dir, unregisters itself and exits with an error. Whatever runs the worker has to start
it again.

### One job per worker

With `--once` the worker exits after one job, so every job runs in a fresh process and nothing a job leaves behind
in QGIS (cached layers, loaded data, memory) reaches the next one. The worker doesn't unregister on such an exit:
its last heartbeat keeps its processes advertised until the next worker booted, otherwise an application would
see them vanish between two jobs.

The production image restarts the worker in a loop inside the container when `FLYTOWER_ONCE` is set (any non empty
value), the `process-worker` of `compose.yml` sets it by default (`FLYTOWER_PROCESS_WORKER_ONCE`, empty switches it
off). A loop is used rather than the restart policy of Docker or Kubernetes, which would apply its back-off to a
container exiting after every job. A worker exiting with an error ends the loop, then the restart policy takes
over. The dev image doesn't know `FLYTOWER_ONCE`, it restarts the worker on changes of the code instead.

To get details on the parameters use:

```shell
docker compose run --rm --entrypoint bash worker -c "uv run python -m flytower.worker.redis --help"
```
