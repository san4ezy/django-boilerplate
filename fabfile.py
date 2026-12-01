import base64
import os
import re
import secrets
import shutil
import string
from collections.abc import Callable
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Any

from fabric import task
from invoke import Collection, Context, Task


class Core:
    @staticmethod
    def load_dotenv(filepath: str | Path = ".env") -> None:
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Env file not found: {filepath}")

        with open(filepath, "r") as file:
            for line in file:
                line = line.strip()
                if line and not line.startswith("#"):
                    key, value = line.split("=", 1)
                    key, value = key.strip(), value.strip().strip('"').strip("'")
                    os.environ[key] = value

    @staticmethod
    def generate_secret(
            length: int = 32,
            is_letters: bool = True,
            is_digits: bool = True,
            is_special_chars: bool = True,
    ) -> str:
        chars = ""
        if is_digits:
            chars += string.digits
        if is_letters:
            chars += string.ascii_letters
        if is_special_chars:
            chars += "!@#%^&*()"
        return "".join(secrets.choice(chars) for _ in range(length))

    @staticmethod
    def generate_fernet() -> str:
        key = os.urandom(32)
        fernet_key = base64.urlsafe_b64encode(key)
        return fernet_key.decode()


class S:
    @staticmethod
    def p(s: object, color: str, style: str) -> str:
        s_str = str(s)
        fs = {
            "normal": 0,
            "blind": 2,
            "italic": 3,
            "underline": 4,
            "highlighted": 7,
        }[style]
        fc = {
            "black": 30,
            "red": 91,
            "green": 92,
            "yellow": 93,
            "blue": 94,
            "purple": 95,
            "cyan": 96,
            "grey": 37,
            "white": 97,
        }[color]
        return f"\x1b[{fs};{fc}m{s_str}\x1b[0m"

    @classmethod
    def normal(cls, s: object) -> str:
        return cls.p(s, color="white", style="normal")

    @classmethod
    def warning(cls, s: object) -> str:
        return cls.p(s, color="yellow", style="normal")

    @classmethod
    def danger(cls, s: object) -> str:
        return cls.p(s, color="red", style="normal")

    @classmethod
    def success(cls, s: object) -> str:
        return cls.p(s, color="green", style="normal")

    @classmethod
    def info(cls, s: object) -> str:
        return cls.p(s, color="blue", style="normal")

    @classmethod
    def secondary(cls, s: object) -> str:
        return cls.p(s, color="blue", style="blind")

    @classmethod
    def highlighted(cls, s: object) -> str:
        return cls.p(s, color="yellow", style="highlighted")


# ==========================================
# ENV & CONSTANTS
# ==========================================

ROOT_ENV = Path(".env")
try:
    Core.load_dotenv(ROOT_ENV)
except FileNotFoundError:
    print(S.danger(f"File {ROOT_ENV} not found"))
    # exit()

ENV = os.getenv("ENV", "development")
PROJECT_NAME = os.getenv("PROJECT_NAME", "default_project_name")
APP_NAME = os.getenv("APP_NAME", "app")
APP_PORT = os.getenv("APP_PORT")
ENV_FILE = Path("environments") / ENV / "app.env"
COMPOSE = Path("environments") / ENV / "docker-compose.yml"

DB_USER = os.getenv("POSTGRES_USER")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD")
DB_NAME = os.getenv("POSTGRES_DB")

TEST_MODE: bool = False


# ==========================================
# UTILS & DECORATORS
# ==========================================
def confirm(
        prompt: str = "Are you sure?",
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator to confirm destructive actions in Invoke context."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def wrapper(c: Any, *args: Any, **kwargs: Any) -> Any:
            confirmation = input(S.danger(f"{prompt} (y/N) ")).strip().lower()
            if confirmation != "y":
                print(S.warning("[Aborted]"))
                return None
            return func(c, *args, **kwargs)

        return wrapper

    return decorator


class Runner:
    """Executes shell commands with progress indicators."""

    @staticmethod
    def run(c: Any, cmds: str | list[str]) -> None:
        cmd_list = [cmds] if isinstance(cmds, str) else cmds

        number = len(cmd_list)
        for n, cmd_str in enumerate(cmd_list):
            counter = f"[{n + 1}/{number}]" if number > 1 else ""
            print(S.info(counter), S.secondary(cmd_str))
            if not TEST_MODE:
                c.run(cmd_str, pty=True)


def build_collection(name: str, cls: type) -> Collection:
    """Collects all @task methods of a class into an Invoke Collection."""
    coll = Collection(name)
    for attr_name in dir(cls):
        if not attr_name.startswith("_"):
            attr = getattr(cls, attr_name)
            if (
                    isinstance(attr, Task)
                    or getattr(attr, "__class__", None).__name__ == "Task"
            ):
                coll.add_task(attr)
    return coll


# ==========================================
# TASKS CLASSES
# ==========================================
class InstallTasks:
    @task
    @confirm(
        "Are you sure you want to setup the project? It will replace existing files!"
    )
    def setup(c: Context) -> None:
        if not InstallTasks._check_env(c):
            return

        env_dir = Path("environments") / ENV
        print(S.info("Env directory"), S.normal(env_dir))

        filenames = (
            ("app.env.example", "app.env"),
            ("docker-compose.yml.example", "docker-compose.yml"),
        )
        for src, dst in filenames:
            print(f"Copying {env_dir / src} -> {env_dir / dst}", end="")
            shutil.copy(env_dir / src, env_dir / dst)
            print(S.success(" [OK]"))

        replaces = {
            "PROJECT_NAME": PROJECT_NAME,
            "APP_NAME": APP_NAME,
            "APP_PORT": APP_PORT,
        }

        with open(COMPOSE) as f:
            content = f.read()
        for key, value in replaces.items():
            if value:
                content = content.replace(f"<{key}>", str(value))
        with open(COMPOSE, "w") as f:
            f.write(content)
        print(S.success("Project env copied."))

        InstallTasks._remove_git(c)

        print(S.warning(
            "!IMPORTANT! Replace standard keys with your own "
            "or run the `keygen` command instead!"
        ))

    @confirm("Do you want to remove a `.git` directory?")
    def _remove_git(c: Context) -> None:
        shutil.rmtree(Path(".git"))
        print(S.success("Git directory removed."))

    def _check_env(c: Context) -> bool:
        if not os.path.exists(ROOT_ENV):
            print(S.warning("Env file not found. Copying from example..."))
            c.run(f"cp {ROOT_ENV}.example {ROOT_ENV}")
            Core.load_dotenv(ROOT_ENV)
            print(S.success("Env copied."))

        if os.getenv("PROJECT_NAME", "boilerplate") == "boilerplate":
            print(S.warning(
                "!IMPORTANT! Edit your `.env` file and re-execute setup command!"
            ))
            return False
        return True

    @task
    @confirm(
        "Are you sure you want to generate keys? It could replace existing values!"
    )
    def keygen(c: Context) -> None:
        replaces = {
            "POSTGRES_PASSWORD": Core.generate_secret(16, is_special_chars=False),
            "SECRET_KEY": Core.generate_secret(50),
            "JWT_SIGNING_KEY": Core.generate_secret(64),
            "JWT_PAYLOAD_ENCRYPTION_KEY": Core.generate_fernet(),
        }
        with open(ENV_FILE) as f:
            content = f.read()
        for key, value in replaces.items():
            content = content.replace(f"<{key}>", value)
        with open(ENV_FILE, "w") as f:
            f.write(content)

        print(S.info(f"Secrets written to {ENV_FILE}"), S.success("[OK]"))

    def _check_secrets(c: Context) -> bool:
        with open(ENV_FILE) as f:
            matches = re.findall(r"<[A-Z0-9_]+>", f.read())
            if matches:
                print(S.danger(f"Secrets are not generated!"))
                print(S.danger(
                    f"It's strongly recommended to run `fab keygen` "
                    f"before starting the application."
                ))
                return False
        return True

class DockerTasks:
    tpl = f"docker compose -f {COMPOSE}"

    @task
    def ps(c: Context) -> None:
        Runner.run(c, f"{DockerTasks.tpl} ps")

    @task
    def up(c: Context) -> None:
        if not InstallTasks._check_secrets(c):
            print(S.danger(f"Stopped due to absence of strong keys. [ERROR]"))
            return
        Runner.run(c, f"{DockerTasks.tpl} up -d")

    @task
    def down(c: Context) -> None:
        Runner.run(c, f"{DockerTasks.tpl} down")

    @task
    def start(c: Context) -> None:
        Runner.run(c, f"{DockerTasks.tpl} start")

    @task
    def stop(c: Context) -> None:
        Runner.run(c, f"{DockerTasks.tpl} stop")

    @task
    def restart(c: Context, args: str = "") -> None:
        Runner.run(c, f"{DockerTasks.tpl} restart {args}".strip())

    @task
    def build(c: Context) -> None:
        Runner.run(c, f"{DockerTasks.tpl} build")

    @task
    def logs(c: Context, args: str = "--tail 100 -f") -> None:
        Runner.run(c, f"{DockerTasks.tpl} logs {APP_NAME} {args}".strip())

    @task
    def bash(c: Context, args: str = "") -> None:
        Runner.run(c, f"{DockerTasks.tpl} exec {APP_NAME} bash {args}".strip())

    @task
    def rebuild(c: Context) -> None:
        Runner.run(
            c,
            [
                f"{DockerTasks.tpl} down",
                f"{DockerTasks.tpl} build",
                f"{DockerTasks.tpl} up -d",
            ],
        )


class DBTasks:
    tpl = f"docker compose -f {COMPOSE}"

    @task
    def backup(c: Context) -> None:
        name = datetime.now().strftime("%Y%m%d%H%M%S")
        dir_name = "backups"
        os.makedirs(dir_name, exist_ok=True)
        Runner.run(
            c,
            f"{DBTasks.tpl} exec db pg_dump -U {DB_USER} {DB_NAME} > {dir_name}/{name}.db",
        )

    @task
    def restore(c: Context) -> None:
        backup_path = Path("backups/")
        files = sorted(
            list(backup_path.glob("??????????????.db")),
            key=lambda p: p.name,
        )
        if not files:
            print(S.danger("ERROR: No backups found"))
            return
        Runner.run(
            c,
            f"{DBTasks.tpl} exec -T db psql -U {DB_USER} {DB_NAME} < {files[-1]}",
        )


class DjangoTasks:
    tpl = f"docker compose -f {COMPOSE} exec {APP_NAME} python apps/core/manage.py"

    @task
    def shell(c: Context) -> None:
        Runner.run(c, f"{DjangoTasks.tpl} shell_plus")

    @task
    def makemigrations(c: Context, args: str = "") -> None:
        Runner.run(c, f"{DjangoTasks.tpl} makemigrations {args}".strip())

    @task
    def migrate(c: Context, args: str = "") -> None:
        Runner.run(c, f"{DjangoTasks.tpl} migrate {args}".strip())

    @task
    def showmigrations(c: Context) -> None:
        Runner.run(c, f"{DjangoTasks.tpl} showmigrations")

    @task
    def createsuperuser(c: Context) -> None:
        Runner.run(c, f"{DjangoTasks.tpl} createsuperuser")

    @task(positional=["name"])
    def startapp(c: Context, name: str = "") -> None:
        if not name:
            print(
                S.danger(
                    "ERROR: `name` argument is required (e.g. fab dj.startapp myapp)"
                )
            )
            return
        Runner.run(
            c,
            [
                f"mkdir -p apps/{name}",
                f"{DjangoTasks.tpl} startapp {name} apps/{name}",
                f"cp -r boilerplate/startapp/* apps/{name}/",
                f"rm apps/{name}/tests.py",
            ],
        )

    @task(positional=["app", "name"])
    def makecommand(c: Context, app: str = "", name: str = "") -> None:
        if not app or not name:
            print(
                S.danger(
                    "ERROR: `app` and `name` are required "
                    "(e.g. fab dj.makecommand core my_cmd)"
                )
            )
            return
        print(S.info(f"Command file: apps/{app}/management/commands/{name}.py"))
        Runner.run(
            c,
            [
                f"mkdir -p apps/{app}/management/commands",
                f"touch apps/{app}/management/__init__.py",
                f"touch apps/{app}/management/commands/__init__.py",
                f"cp boilerplate/makecommand/example.py "
                f"apps/{app}/management/commands/{name}.py",
            ],
        )


class ToolsTasks:
    tpl = f"docker compose -f {COMPOSE} exec {APP_NAME} python apps/core/manage.py"

    @task
    def populate(c: Context) -> None:
        Runner.run(c, f"{ToolsTasks.tpl} populate")


class TestTasks:
    env = (
        'DJANGO_SETTINGS_MODULE="config.settings.test" '
    )
    cov_targets = (
        "--cov=apps/core/apps --cov=apps/gateway --cov=apps/tui/src "
        "--cov=libs/core_schemas/src --cov=libs/core_utils/src"
    )

    @task
    def all(c: Context, args: str = "") -> None:
        Runner.run(c, f"{TestTasks.env} uv run pytest -c pytest.ini {args}".strip())

    @task
    def core(c: Context, args: str = "") -> None:
        Runner.run(
            c,
            f"{TestTasks.env} uv run pytest -c pytest.ini apps/core {args}".strip(),
        )

    @task(aliases=["cov"])
    def coverage(c: Context, args: str = "") -> None:
        Runner.run(
            c,
            f"{TestTasks.env} uv run pytest -c pytest.ini {TestTasks.cov_targets} "
            f"--cov-report=term-missing:skip-covered {args}".strip(),
        )

    @task
    def html(c: Context, args: str = "") -> None:
        Runner.run(
            c,
            f"{TestTasks.env} uv run pytest -c pytest.ini {TestTasks.cov_targets} "
            f"--cov-report=html:coverage_html {args}".strip(),
        )


class LinterTasks:
    @task(name="ruff-check", aliases=["ruff"])
    def ruff_check(c: Context, t: str = ".") -> None:
        Runner.run(c, f"uv run ruff check {t}")

    @task(name="ruff-format", aliases=["format"])
    def ruff_format(c: Context, t: str = ".") -> None:
        Runner.run(c, f"uv run ruff format {t}")

    @task(name="ruff-fix", aliases=["fix"])
    def ruff_fix(c: Context, t: str = ".") -> None:
        Runner.run(c, f"uv run ruff check --fix {t}")

    @task(name="black-check")
    def black_check(c: Context, t: str = ".") -> None:
        Runner.run(c, f"uv run black --check {t}")

    @task(name="black-fix", aliases=["black"])
    def black_fix(c: Context, t: str = ".") -> None:
        Runner.run(c, f"uv run black {t}")

    @task(name="isort-check")
    def isort_check(c: Context, t: str = ".") -> None:
        Runner.run(c, f"uv run isort --check-only {t}")

    @task(name="isort-fix", aliases=["isort"])
    def isort_fix(c: Context, t: str = ".") -> None:
        Runner.run(c, f"uv run isort {t}")

    @task
    def flake8(c: Context, t: str = ".") -> None:
        Runner.run(c, f"uv run flake8 {t}")

    @task
    def mypy(c: Context, t: str = ".") -> None:
        Runner.run(c, f"uv run mypy {t}")

    @task
    def all(c: Context, t: str = ".") -> None:
        Runner.run(
            c,
            [
                f"uv run ruff check {t}",
                f"uv run black --check {t}",
                f"uv run isort --check-only {t}",
                f"uv run flake8 {t}",
                f"uv run mypy {t}",
            ],
        )

    @task(name="all-fix")
    def all_fix(c: Context, t: str = ".") -> None:
        Runner.run(
            c,
            [
                f"uv run isort {t}",
                f"uv run ruff check --fix {t}",
                f"uv run ruff format {t}",
                f"uv run black {t}",
            ],
        )


# ==========================================
# NAMESPACE REGISTRATION
# ==========================================
ns = Collection()

# Root tasks
ns.add_task(InstallTasks.setup, name="setup")
ns.add_task(InstallTasks.keygen, name="keygen")

# Subcollections
ns.add_collection(build_collection("docker", DockerTasks))
ns.add_collection(build_collection("db", DBTasks))
ns.add_collection(build_collection("dj", DjangoTasks))
ns.add_collection(build_collection("django", DjangoTasks))
ns.add_collection(build_collection("tools", ToolsTasks))
ns.add_collection(build_collection("test", TestTasks))
ns.add_collection(build_collection("lint", LinterTasks))
