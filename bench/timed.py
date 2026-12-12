"""Lance une commande et mesure temps réel et pic de mémoire (RSS max des processus enfants).

Usage : python timed.py <sortie.json> -- cmd args...
"""
from __future__ import annotations

import json
import subprocess
import sys
import time


def run_timed(cmd: list[str], timeout: float | None = None, log_path: str | None = None) -> dict:
    import os
    import signal
    t0 = time.perf_counter()
    log = open(log_path, "w") if log_path else subprocess.DEVNULL
    p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    rc, ru = None, None
    try:
        while True:
            pid, status, ru = os.wait4(p.pid, os.WNOHANG)
            if pid:
                rc = os.waitstatus_to_exitcode(status)
                break
            if timeout and time.perf_counter() - t0 > timeout:
                os.killpg(p.pid, signal.SIGKILL)
                _, status, ru = os.wait4(p.pid, 0)
                rc = "timeout"
                break
            time.sleep(0.2)
    finally:
        p.returncode = rc if isinstance(rc, int) else -9
        if log_path:
            log.close()
    wall = time.perf_counter() - t0
    # ru_maxrss (Linux, Ko) de CE processus enfant (et de ses descendants attendus) via wait4
    rss_mb = ru.ru_maxrss / 1024 if ru else None
    return {"returncode": rc, "wall_s": wall, "peak_rss_mb_children_max": rss_mb}


if __name__ == "__main__":
    out = sys.argv[1]
    cmd = sys.argv[sys.argv.index("--") + 1:]
    r = run_timed(cmd)
    json.dump(r, open(out, "w"), indent=2)
    sys.exit(0 if r["returncode"] == 0 else 1)
