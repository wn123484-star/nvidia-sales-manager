# -*- coding: utf-8 -*-
"""
microservices/cluster_runner.py
============================================================================
NEXORA V20.0 — STANDALONE MICROSERVICE & 9-PROCESS CLUSTER LAUNCHER
============================================================================
Cách sử dụng:
  1) Chạy độc lập 1 Microservice trên cổng riêng với CSDL cô lập của nó:
       python -m microservices.cluster_runner --service svc_warranty --port 8106
  2) Khởi chạy toàn bộ Cụm 8 Microservices (8101..8108) + API Gateway (8000):
       python -m microservices.cluster_runner --all
============================================================================
"""
import argparse
import importlib
import os
import signal
import subprocess
import sys
import time
from database.multi_db_manager import SERVICE_DB_SPECS, ensure_multi_db_initialized_and_migrated

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


def run_single_microservice(service_id: str, host: str = "127.0.0.1", port: int = None):
    if service_id not in SERVICE_DB_SPECS:
        raise SystemExit(f"Unknown service_id '{service_id}'. Valid: {list(SERVICE_DB_SPECS.keys())}")
    ensure_multi_db_initialized_and_migrated()
    spec = SERVICE_DB_SPECS[service_id]
    eff_port = int(port or spec["port"])
    mod = importlib.import_module(f"microservices.{service_id}.service_app")
    svc_app = mod.create_standalone_service_app()
    print(
        f"[{service_id.upper()}] Listening on http://{host}:{eff_port} "
        f"| Dedicated DB: {spec['db_filename']}",
        flush=True,
    )
    svc_app.run(host=host, port=eff_port, debug=False, use_reloader=False, threaded=True)


def run_full_cluster(gateway_port: int = 8000):
    ensure_multi_db_initialized_and_migrated()
    procs = []
    py_exe = sys.executable

    print("=" * 74, flush=True)
    print("NEXORA MALL V20.0 - STARTING 8 MICROSERVICES + API GATEWAY CLUSTER", flush=True)
    print("=" * 74, flush=True)

    try:
        for sid, spec in SERVICE_DB_SPECS.items():
            env = dict(os.environ)
            env["PYTHONUTF8"] = "1"
            env["PYTHONIOENCODING"] = "utf-8"
            p = subprocess.Popen(
                [py_exe, "-m", "microservices.cluster_runner", "--service", sid, "--port", str(spec["port"])],
                cwd=BASE_DIR,
                env=env,
            )
            procs.append((sid, p))
            time.sleep(0.15)

        if os.environ.get("NEXORA_CLUSTER_DRYRUN") == "1":
            time.sleep(1.5)
            print("CLUSTER DRYRUN OK", flush=True)
            return

        gw_env = dict(os.environ)
        gw_env["NEXORA_GATEWAY_MODE"] = "cluster"
        gw_env["PORT"] = str(gateway_port)
        gw_env["PYTHONUTF8"] = "1"
        gw_env["PYTHONIOENCODING"] = "utf-8"
        gw_proc = subprocess.Popen([py_exe, os.path.join(BASE_DIR, "app.py")], cwd=BASE_DIR, env=gw_env)
        procs.append(("api_gateway", gw_proc))

        while True:
            time.sleep(1.0)
            if gw_proc.poll() is not None:
                break
    except KeyboardInterrupt:
        print("\n[CLUSTER] Shutting down all 8 microservices + API Gateway...", flush=True)
    finally:
        for name, pr in reversed(procs):
            if pr.poll() is None:
                try:
                    pr.terminate()
                    pr.wait(timeout=3)
                except Exception:
                    try:
                        pr.kill()
                    except Exception:
                        pass


def main():
    parser = argparse.ArgumentParser(description="Nexora V20.0 Microservice Runner")
    parser.add_argument("--service", type=str, default="", help="Service ID (e.g. svc_warranty)")
    parser.add_argument("--host", type=str, default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--all", action="store_true", help="Launch all 8 microservices + Gateway")
    args = parser.parse_args()

    if args.all:
        run_full_cluster(gateway_port=args.port or int(os.environ.get("PORT", 8000)))
    elif args.service:
        run_single_microservice(args.service, host=args.host, port=args.port or None)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
