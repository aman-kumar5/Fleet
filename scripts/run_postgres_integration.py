"""Run the PostgreSQL integration suite in a disposable local cluster.

Set PG_BIN to the directory containing PostgreSQL 16 executables.
"""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory


def main():
    binary = Path(os.environ["PG_BIN"]).resolve()
    suffix = ".exe" if os.name == "nt" else ""

    def run(name, *args):
        subprocess.run([str(binary / (name + suffix)), *map(str, args)], check=True)

    with TemporaryDirectory(prefix="supplychainiq-pg-") as tmp:
        root = Path(tmp)
        data = root / "data"
        password = secrets.token_urlsafe(32)
        password_file = root / "password"
        password_file.write_text(password, encoding="utf-8")
        run("initdb", "-D", data, "-U", "prototype_test", "--auth=scram-sha-256", "--pwfile", password_file)
        password_file.unlink()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        run("pg_ctl", "-D", data, "-l", root / "postgres.log", "-o", f"-h 127.0.0.1 -p {port}", "-w", "start")
        try:
            env = os.environ.copy()
            env["SUPPLYCHAINIQ_PG_TEST_URL"] = f"postgresql+psycopg://prototype_test:{password}@127.0.0.1:{port}/postgres"
            result = subprocess.run([sys.executable, "-m", "pytest", "tests/test_postgres_integration.py", "-q"], env=env)
            return result.returncode
        finally:
            run("pg_ctl", "-D", data, "-m", "fast", "-w", "stop")


if __name__ == "__main__":
    sys.exit(main())
