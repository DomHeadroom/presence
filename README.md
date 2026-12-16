# Presence

Home automation system for controlling doors electronically and logging accesses

## Setup

0. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). On DietPi:

```sh
dietpi-software install 217
```

or with the official installer (no root required):

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

1. Install the required modules. This creates a `.venv` with a Python 3.12+ interpreter (developed on 3.14) and installs the project plus dev tooling.

```sh
uv sync
```

On the Raspberry Pi that drives the real gates, sync the `prod` extra instead. This pulls in `rpi-lgpio`, `mysqlclient` and `gunicorn`; `rpi-lgpio` requires kernel >= 5.11 and must not be installed alongside the classic `RPi.GPIO`.

```sh
uv sync --extra prod
```

2. Configuration comes from environment variables. For development, `DEBUG=1` is enough (it uses a fixed dev key and only accepts localhost):

```sh
export DEBUG=1
```

In production leave `DEBUG` unset and set:

| Variable | Example | |
|---|---|---|
| `SECRET_KEY` | output of `uv run python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"` | required, the app refuses to start without it |
| `ALLOWED_HOSTS` | `presence.example.org,10.87.1.4` | comma-separated |

Optional, the defaults match the current HLCS setup:

| Variable | Default | |
|---|---|---|
| `MODEM_PORT` | `/dev/serial0` | Raspberry Pi GPIO UART; `/dev/ttyUSB0` for a USB adapter |
| `TRUSTED_PROXIES` | `10.87.1.1,10.87.1.4` | reverse proxies stripped from `X-Forwarded-For`; never leave it empty |
| `IP_PATTERN` | `^10\.87\.1\.\d{1,3}$` | regex of the addresses allowed to open the internal door |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | unset (SQLite) | setting `DB_NAME` switches to MySQL (needs the `prod` extra) |

3. Create the db. Default is sqlite, you will be asked to create a superuser

```sh
uv run python src/manage.py migrate
```

4. You are now able to run the app. The webserver will be available at the specified port.

```sh
uv run python src/manage.py runserver 8080
```

## Modules

- `gatecontrol` — Provides abstract interface and REST API for doors control and logging
- `hlcs` — Implementation based on the hardware used at Hacklab Cosenza

## Usage

The available doors (`internal` and `external`) are defined in the `GATES` dictionary in `src/presence/settings.py`.

List the doors and their state by running the server and querying it

```sh
uv run python src/manage.py runserver 8080
curl http://localhost:8080/gates/
```

To issue the `open_gate` command send an authenticated POST request at the relative endpoint

```sh
curl -X POST http://localhost:8080/gates/internal/open/
```
