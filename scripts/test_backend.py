"""Run the backend suite against a disposable, isolated Docker Compose project.

Invoke from any directory with ``python path/to/scripts/test_backend.py``.
The harness never reads the repository's .env files. Generated credentials are
passed only in the Compose child environment and are discarded after the run.
An interrupted/failed run still attempts to remove its unique project. Exit 2
indicates setup or cleanup failure; otherwise the test/build exit code is kept.
"""

from __future__ import annotations

import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
COMPOSE_FILE = ROOT / "infrastructure" / "docker-compose.test.yml"


def run_checks(command: list[str], environment: dict[str, str]) -> int:
    """Stop the Compose client before cleanup if the user interrupts it."""
    process = subprocess.Popen(command, cwd=ROOT, env=environment)
    try:
        return process.wait()
    except KeyboardInterrupt:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)
        raise


def main() -> int:
    docker = shutil.which("docker")
    if docker is None:
        print("Docker CLI was not found. Start Docker Desktop and retry.", file=sys.stderr)
        return 2
    if not COMPOSE_FILE.is_file():
        print(f"Test Compose file was not found: {COMPOSE_FILE}", file=sys.stderr)
        return 2

    project = f"traceback-test-{uuid4().hex}"
    # Explicit CLI options and an empty env file prevent ambient Compose
    # configuration or the repository's .env from selecting another project.
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith(("COMPOSE_", "TB_TEST_", "TRACEBACK_"))
    }
    environment.update(
        TB_TEST_DB_PASSWORD=secrets.token_hex(32),
        TB_TEST_OTP_PEPPER=secrets.token_hex(32),
        TB_TEST_TOKEN_SIGNING_KEY=secrets.token_hex(32),
        TB_TEST_DEVICE_DATA_KEY=secrets.token_hex(32),
    )

    with tempfile.TemporaryDirectory(prefix="traceback-test-") as temporary:
        empty_env = Path(temporary) / "empty.env"
        empty_env.write_text("", encoding="utf-8")
        compose = [
            docker,
            "compose",
            "--project-name", project,
            "--project-directory", str(COMPOSE_FILE.parent),
            "--env-file", str(empty_env),
            "--file", str(COMPOSE_FILE),
        ]
        test_exit = 2
        cleanup_ok = False
        print(f"Running backend checks in isolated Docker project {project}.", flush=True)
        try:
            test_exit = run_checks(
                compose + [
                    "up", "--build", "--abort-on-container-exit",
                    "--exit-code-from", "tests", "--attach", "tests", "tests",
                ],
                environment,
            )
        except KeyboardInterrupt:
            test_exit = 130
            print("Interrupted; removing the isolated test project.", file=sys.stderr)
        except (OSError, subprocess.SubprocessError) as error:
            print(f"Could not complete the Docker test run: {error}", file=sys.stderr)
        finally:
            # A second Ctrl+C must not cut off the bounded cleanup attempt.
            previous_sigint = signal.signal(signal.SIGINT, signal.SIG_IGN)
            try:
                cleanup = subprocess.run(
                    compose + [
                        "down", "--volumes", "--remove-orphans",
                        "--rmi", "local", "--timeout", "10",
                    ],
                    cwd=ROOT,
                    env=environment,
                    timeout=60,
                    check=False,
                )
                cleanup_ok = cleanup.returncode == 0
            except (OSError, subprocess.SubprocessError) as error:
                print(f"Test-project cleanup failed: {error}", file=sys.stderr)
            finally:
                signal.signal(signal.SIGINT, previous_sigint)

        if not cleanup_ok:
            print(
                f"Cleanup did not finish for {project}; test/build exit was {test_exit}.",
                file=sys.stderr,
            )
            return 2
        print(f"Isolated test project removed; test/build exit was {test_exit}.", flush=True)
        return test_exit if test_exit >= 0 else 128 - test_exit


if __name__ == "__main__":
    raise SystemExit(main())
