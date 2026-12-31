[![TestSuite](https://github.com/opengisch/flytower/actions/workflows/test.yaml/badge.svg)](https://github.com/opengisch/flytower/actions/workflows/test.yaml)
[![Docs](https://github.com/opengisch/flytower/actions/workflows/docs.yml/badge.svg)](https://opengisch.github.io/flytower/)
![Python](https://img.shields.io/badge/python-%3E%3D3.12-blue)
[![Release](https://img.shields.io/github/v/release/opengisch/flytower)](https://github.com/opengisch/flytower/releases)
[![Docker Pulls](https://img.shields.io/docker/pulls/opengisch/flytower)](https://hub.docker.com/r/opengisch/flytower)

[![License](https://img.shields.io/github/license/opengisch/flytower)](LICENSE)
![GitHub Contributors](https://img.shields.io/github/contributors/opengisch/flytower)
![GitHub Issues](https://img.shields.io/github/issues/opengisch/flytower)
![GitHub Pull Requests](https://img.shields.io/github/issues-pr/opengisch/flytower)
![GitHub last commit](https://img.shields.io/github/last-commit/opengisch/flytower)

[![Powered by QGIS](https://img.shields.io/badge/powered%20by-QGIS-589632?logo=qgis&logoColor=white)](https://qgis.org)
[![Fed by Redis](https://img.shields.io/badge/fed%20by-Redis-DC382D?logo=redis&logoColor=white)](https://redis.io)

# Flytower

Look up above a theatre stage and you'll find the fly tower, a tall hidden space where backdrops,
lights and whole sceneries hang on battens and wait for their cue. Between two scenes the fly system
lowers the next scenery onto the stage and lifts the old one away, and if you never noticed it
happening, it did its job exactly right. Flytower plays this part for your geodata: whenever an
application calls for a map, a legend, features or a process, the scenery prepared in QGIS is lowered
onto the stage, and nobody in the audience needs to see the ropes. The stagehands pulling them
are automated workers.

Workers based on QGIS, in pure python. Stateless, fed by a redis queue, every job brings
everything the worker needs to know about the layers it has to handle.

## Commands

```shell
cp .env.dev.example .env
```

```shell
docker compose up --watch --remove-orphans
```

```shell
docker compose run --rm --entrypoint bash worker -c "uv run pytest"
```

```shell
docker compose run --rm --entrypoint bash worker -c "uv run mkdocs build -f docs/mkdocs.yml -d site"
```

## DEV

The provided compose does offer a virtual environment inside the
worker service container. You may want to use this with your IDE for
code completion. It's located inside the container at `/home/appuser/.venv`.

Either you use the container directly or the
provided [devcontainer](.devcontainer/devcontainer.json)
which attaches your IDE to the worker service. Inside the devcontainer the worker is not
started
automatically (`DEV_AUTOSTART=0`), you start it yourself:

```shell
/usr/local/bin/dev.start.worker.sh
```

## Based on QGIS

Flytower is built on [QGIS](https://qgis.org) and its python bindings, every map, legend and
feature it delivers is rendered by QGIS itself. It is an independent project and neither an official
QGIS product nor endorsed by the QGIS project. QGIS is free and open source software, if Flytower is
useful to you, consider [supporting QGIS](https://qgis.org/funding/donate/).

## Contributors

[![Contributors](https://contrib.rocks/image?repo=opengisch/flytower)](https://github.com/opengisch/flytower/graphs/contributors)
