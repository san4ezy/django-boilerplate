# Modern Django 6.x Boilerplate

A feature-rich, high-performance boilerplate for Django + Django REST Framework projects, built with **Python 3.14+**, **Django 6.x**, **`uv`** dependency management, and containerized with **Docker Compose**.

All project setup, container operations, database tasks, testing, and code quality checks are automated via **`Fabric` (`fabfile.py`)**.

---

## Tech Stack

- **Python:** 3.14+
- **Framework:** Django 6.x, Django REST Framework
- **Dependency & Environment Management:** `uv` via `pyproject.toml`
- **Containerization:** Docker & Docker Compose (multi-stage build, non-root user, health checks)
- **Database:** PostgreSQL 18.6
- **Task Automation:** `Fabric` (`fabfile.py`)
- **Code Quality & Testing:** Pytest, Ruff, Black, isort, Flake8, mypy, factory-boy

---

## Prerequisites

Before starting, ensure you have the following installed on your system:

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose
- [`uv`](https://docs.astral.sh/uv/) (used to manage the local environment and execute Fabric tasks)
- `git`

---

## Quick Start

Get your project up and running in less than 5 minutes:

### 1. Initialize Environment Configuration

Copy environment templates and replace initial project placeholders (prompts for confirmation):

```bash
uv run fab setup
```

### 2. Generate Cryptographic Keys

Generate random secure keys (`POSTGRES_PASSWORD`, `SECRET_KEY`, `JWT_SIGNING_KEY`, `JWT_PAYLOAD_ENCRYPTION_KEY`) and save them to `.env`:

```bash
uv run fab keygen
```

### 3. Build & Run Containers

Build Docker images and start containers in the background:

```bash
uv run fab docker.build
uv run fab docker.up
```

### 4. Apply Database Migrations & Create Superuser

```bash
uv run fab dj.migrate
uv run fab dj.createsuperuser
```

Your Django application is now running at: `http://localhost:8000/admin/`

---

## Available Commands

Run `uv run fab --list` (or `fab --list` inside an activated virtual environment) to view all available namespaces and tasks. Note that `dj.*` and `django.*` are interchangeable aliases.

### Setup & Secrets

- `uv run fab setup` — Copy environment templates and populate project placeholders.
- `uv run fab keygen` — Generate secure random secrets and write them to `.env`.

### Docker Operations (`docker.*`)

- `uv run fab docker.build` — Build Docker service images.
- `uv run fab docker.up` — Start containers in background.
- `uv run fab docker.down` — Stop and remove running containers.
- `uv run fab docker.start` — Start existing stopped containers.
- `uv run fab docker.stop` — Stop running containers without removing them.
- `uv run fab docker.restart` — Restart containers (accepts optional `--args`).
- `uv run fab docker.rebuild` — Full rebuild cycle (`down` -> `build` -> `up`).
- `uv run fab docker.logs` — Tail application container logs (defaults to `--tail 100 -f`).
- `uv run fab docker.ps` — List running project containers.
- `uv run fab docker.bash` — Open interactive bash session inside the application container.

### Django Management & Generators (`dj.*` / `django.*`)

- `uv run fab dj.migrate` — Apply database migrations (accepts optional `--args`).
- `uv run fab dj.makemigrations` — Generate new database migrations (accepts optional `--args`).
- `uv run fab dj.showmigrations` — List status of all migrations.
- `uv run fab dj.createsuperuser` — Create a Django superuser interactively.
- `uv run fab dj.shell` — Open interactive Django shell (`shell_plus`).
- `uv run fab dj.startapp <name>` — Scaffold a new Django app under `apps/<name>` from `boilerplate/startapp/`.
- `uv run fab dj.makecommand <app> <name>` — Scaffold a new management command in `apps/<app>/management/commands/<name>.py`.

### Project Tools (`tools.*`)

- `uv run fab tools.populate` — Run the custom `populate` management command to seed initial data.

### Database Backup & Restore (`db.*`)

- `uv run fab db.backup` — Dump PostgreSQL database into `backups/<timestamp>.db`.
- `uv run fab db.restore` — Restore PostgreSQL database from the latest `.db` dump in `backups/`.

### Testing (`test.*`)

Tests run locally via `uv run pytest` using `config.settings.test`:

- `uv run fab test.all` — Run the full test suite.
- `uv run fab test.core` — Run tests specifically for `apps/core`.
- `uv run fab test.coverage` (alias: `test.cov`) — Run tests with a terminal missing-lines coverage report.
- `uv run fab test.html` — Generate an HTML coverage report in `coverage_html/`.

### Code Quality & Linters (`lint.*`)

Linters run locally via `uv run` and accept an optional target path `-t <path>` (defaults to `.`):

- `uv run fab lint.all` — Run all quality checks (`ruff check`, `black --check`, `isort --check-only`, `flake8`, `mypy`).
- `uv run fab lint.all-fix` — Auto-fix imports and formatting (`isort`, `ruff check --fix`, `ruff format`, `black`).
- `uv run fab lint.ruff-check` (alias: `lint.ruff`) — Run Ruff linter.
- `uv run fab lint.ruff-format` (alias: `lint.format`) — Format code with Ruff.
- `uv run fab lint.ruff-fix` (alias: `lint.fix`) — Auto-fix lint issues with Ruff.
- `uv run fab lint.black-check` — Check code formatting with Black.
- `uv run fab lint.black-fix` (alias: `lint.black`) — Auto-format code with Black.
- `uv run fab lint.isort-check` — Check import sorting with isort.
- `uv run fab lint.isort-fix` (alias: `lint.isort`) — Auto-sort imports with isort.
- `uv run fab lint.flake8` — Run Flake8 linter.
- `uv run fab lint.mypy` — Perform static type checking with mypy.

---

## Project Structure

```text
ROOT/
├── apps/                # Application modules (core, users, etc.)
│   ├── core/            # Base abstract models, helpers, and manage.py
│   └── users/           # Custom user model and authentication
├── boilerplate/         # Generator templates
│   ├── startapp/        # Template for new Django apps
│   └── makecommand/     # Template for management commands
├── config/              # Django settings split by environment
│   └── settings/        # base.py, development.py, production.py, staging.py, test.py
├── environments/        # Isolated environment templates & configs
│   ├── development/     # .env.example, docker-compose.yml.example
│   ├── production/      # .env.example, docker-compose.yml.example
│   └── staging/         # .env.example, docker-compose.yml.example
├── Dockerfile           # Python 3.14+ multi-stage Dockerfile with uv
├── fabfile.py           # Fabric task definitions
└── pyproject.toml       # Single config for dependencies (uv) & dev tools
```