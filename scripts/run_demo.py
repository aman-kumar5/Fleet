"""Run the full prototype against a disposable PostgreSQL cluster.

Set PG_BIN to the PostgreSQL 16 binary directory and install frontend dependencies.
The cluster and processes are removed when the command stops.
"""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    binary = Path(os.environ["PG_BIN"]).resolve()
    suffix = ".exe" if os.name == "nt" else ""

    def pg(name, *args):
        subprocess.run([str(binary / (name + suffix)), *map(str, args)], check=True, cwd=ROOT)

    with TemporaryDirectory(prefix="supplychainiq-demo-") as tmp:
        root = Path(tmp)
        password = secrets.token_urlsafe(32)
        pwfile = root / "password"
        pwfile.write_text(password, encoding="utf-8")
        data = root / "data"
        pg("initdb", "-D", data, "-U", "prototype_demo", "--auth=scram-sha-256", "--pwfile", pwfile)
        pwfile.unlink()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        pg("pg_ctl", "-D", data, "-l", root / "postgres.log", "-o", f"-h 127.0.0.1 -p {port}", "-w", "start")
        processes = []
        env = os.environ.copy()
        env["DATABASE_URL"] = f"postgresql+psycopg://prototype_demo:{password}@127.0.0.1:{port}/postgres"
        try:
            for command in (["alembic", "upgrade", "head"], ["supplychainiq.db.ingest"],
                            ["supplychainiq.db.ingest_evidence"]):
                subprocess.run([sys.executable, "-m", *command], cwd=ROOT, env=env, check=True)
            processes.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "supplychainiq.api:app",
                "--host", "127.0.0.1", "--port", "8000"], cwd=ROOT, env=env))
            processes.append(subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--port", "5173", "--strictPort"],
                cwd=ROOT / "frontend", env=env))
            for _ in range(120):
                if any(p.poll() is not None for p in processes):
                    raise RuntimeError("A demo process stopped")
                try:
                    with urlopen("http://127.0.0.1:8000/health", timeout=1), urlopen("http://127.0.0.1:5173", timeout=1):
                        break
                except OSError:
                    time.sleep(.5)
            else:
                raise RuntimeError("Demo startup timed out")
            print("Demo ready at http://127.0.0.1:5173", flush=True)
            while all(p.poll() is None for p in processes):
                time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            for process in processes:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=15)
            pg("pg_ctl", "-D", data, "-m", "fast", "-w", "stop")


if __name__ == "__main__":
    main()
