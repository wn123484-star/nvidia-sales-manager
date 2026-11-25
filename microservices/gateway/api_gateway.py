# -*- coding: utf-8 -*-
"""
microservices/gateway/api_gateway.py
============================================================================
NEXORA V20.0 — API GATEWAY, REVERSE-PROXY ROUTER & MULTI-DB TOPOLOGY API
============================================================================
- Hợp nhất 08 Microservice Domains (`svc_identity` .. `svc_admin_ops`).
- Hỗ trợ 2 chế độ vận hành:
  1) `unified` (Mặc định): Gắn trực tiếp 08 Microservice packages trên cùng
     tiến trình Gateway kết nối vào 08 CSDL SQLite WAL vật lý độc lập.
  2) `cluster` (`NEXORA_GATEWAY_MODE=cluster`): Chuyển tiếp HTTP Reverse-Proxy
     tới 08 tiến trình Microservice độc lập (`127.0.0.1:8101..8108`) kèm cơ chế
     Circuit-Breaker tự động dự phòng sang xử lý nội bộ nếu worker đang khởi động.
- Cung cấp các API giám sát kiến trúc Microservice:
  - `GET /api/microservices/topology`
  - `GET /api/microservices/health`
  - `POST /api/microservices/event-bus/test` (Admin-only)
============================================================================
"""
import os
import time
import urllib.error
import urllib.request
from flask import Response, jsonify, request, session
from database.multi_db_manager import (
    SERVICE_DB_SPECS,
    get_isolated_service_db,
    get_multi_db_topology_snapshot,
)
from microservices.event_bus import list_recent_domain_events, publish_domain_event

_GATEWAY_BOOT_TS = time.time()

_CROSS_SERVICE_EVENT_HOOKS = {
    "/api/payment/qr-session/confirm": ("PAYMENT_QR_CONFIRMED", "svc_payment", "svc_orders"),
    "/api/orders/checkout": ("ORDER_CHECKOUT_CREATED", "svc_orders", "svc_payment"),
    "/api/auctions/bid": ("AUCTION_BID_PLACED", "svc_engagement", "svc_payment"),
    "/api/mobile/ai-trade-in-accept": ("TRADE_IN_VOUCHER_ISSUED", "svc_warranty", "svc_engagement"),
    "/api/admin-dispute/disputes/create-user-case": ("ARBITRATION_CASE_OPENED", "svc_arbitration", "svc_orders"),
    "/api/admin/ecosystem-bots/tick": ("ECOSYSTEM_BOT_SIMULATION_TICK", "svc_admin_ops", "svc_orders"),
}

# Longest-prefix routing table for Reverse-Proxy Cluster Mode
_PREFIX_TO_SERVICE = []
for _sid, _spec in SERVICE_DB_SPECS.items():
    for _pfx in _spec["route_prefixes"]:
        _PREFIX_TO_SERVICE.append((_pfx, _sid, _spec["port"]))
_PREFIX_TO_SERVICE.sort(key=lambda x: len(x[0]), reverse=True)


def resolve_target_microservice_for_path(path: str):
    p = str(path or "")
    for pfx, sid, port in _PREFIX_TO_SERVICE:
        if p == pfx or p.startswith(pfx + "/"):
            return sid, port
    return None, None


def _is_current_session_admin() -> bool:
    uid = session.get("user_id")
    if not uid:
        return False
    conn = None
    try:
        conn = get_isolated_service_db("svc_identity")
        r = conn.execute("SELECT role FROM users WHERE id = ? LIMIT 1", (int(uid),)).fetchone()
        return bool(r and str(r["role"] or "").strip().lower() == "admin")
    except Exception:
        return False
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def register_gateway_observability_and_proxy(app):
    @app.before_request
    def _gateway_cluster_reverse_proxy():
        if os.environ.get("NEXORA_GATEWAY_MODE", "unified").strip().lower() != "cluster":
            return None
        if request.headers.get("X-Nexora-Gateway-Forwarded") == "1":
            return None
        if request.path.startswith("/api/microservices/"):
            return None
        sid, port = resolve_target_microservice_for_path(request.path)
        if not sid or not port:
            return None

        qs = request.query_string.decode("utf-8", errors="ignore")
        target_url = f"http://127.0.0.1:{port}{request.path}" + (f"?{qs}" if qs else "")
        body = request.get_data() if request.method in ("POST", "PUT", "PATCH", "DELETE") else None
        req_headers = {"X-Nexora-Gateway-Forwarded": "1"}
        for hk in ("Content-Type", "Cookie", "Authorization", "X-Nexora-Token", "X-Mobile-Token", "Accept"):
            hv = request.headers.get(hk)
            if hv:
                req_headers[hk] = hv

        up_req = urllib.request.Request(target_url, data=body, headers=req_headers, method=request.method)
        try:
            with urllib.request.urlopen(up_req, timeout=4.0) as up_resp:
                raw_data = up_resp.read()
                resp = Response(raw_data, status=up_resp.status)
                ct = up_resp.headers.get("Content-Type")
                if ct:
                    resp.headers["Content-Type"] = ct
                for sc in up_resp.headers.get_all("Set-Cookie") or []:
                    resp.headers.add("Set-Cookie", sc)
                resp.headers["X-Served-By-Microservice"] = f"{sid}:{port}"
                return resp
        except urllib.error.HTTPError as he:
            raw_err = he.read()
            resp = Response(raw_err, status=he.code)
            ct = he.headers.get("Content-Type") if he.headers else "application/json"
            if ct:
                resp.headers["Content-Type"] = ct
            resp.headers["X-Served-By-Microservice"] = f"{sid}:{port}"
            return resp
        except Exception:
            # Circuit-Breaker: seamlessly fall back to local mounted domain package!
            return None

    @app.route("/api/microservices/health", methods=["GET"])
    def gateway_microservices_health_api():
        mode = os.environ.get("NEXORA_GATEWAY_MODE", "unified").strip().lower()
        probe_workers = str(request.args.get("probe_workers") or ("1" if mode == "cluster" else "0")) == "1"
        services_health = []
        all_ok = True

        for sid, spec in SERVICE_DB_SPECS.items():
            db_ok = False
            ic_val = "error"
            t_cnt = 0
            conn = None
            try:
                conn = get_isolated_service_db(sid)
                ic_val = str(conn.execute("PRAGMA integrity_check").fetchone()[0]).lower()
                t_cnt = conn.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                ).fetchone()[0]
                db_ok = (ic_val == "ok") and (t_cnt >= 1)
            except Exception as ex:
                ic_val = str(ex)
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass

            worker_online = None
            if probe_workers:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{spec['port']}/health", timeout=0.8) as wr:
                        worker_online = (wr.status == 200)
                except Exception:
                    worker_online = False

            if not db_ok:
                all_ok = False
            services_health.append({
                "service_id": sid,
                "title": spec["title"],
                "port": spec["port"],
                "db_filename": spec["db_filename"],
                "db_healthy": db_ok,
                "integrity": ic_val,
                "owned_tables": int(t_cnt),
                "worker_process_online": worker_online,
            })

        return jsonify({
            "ok": all_ok,
            "gateway_mode": mode,
            "uptime_seconds": round(time.time() - _GATEWAY_BOOT_TS, 1),
            "service_count": len(services_health),
            "services": services_health,
        }), 200

    @app.route("/api/microservices/topology", methods=["GET"])
    def gateway_microservices_topology_api():
        snap = get_multi_db_topology_snapshot()
        for item in snap.get("services", []):
            item.setdefault("size_kb", item.get("db_size_kb", 0))
            item.setdefault("integrity", "ok")
        snap["databases"] = snap.get("services", [])
        snap["gateway_business_tables_count"] = snap.get("coordinator_business_tables", 0)
        is_adm = _is_current_session_admin()
        snap["ok"] = True
        snap["gateway_mode"] = os.environ.get("NEXORA_GATEWAY_MODE", "unified").strip().lower()
        snap["uptime_seconds"] = round(time.time() - _GATEWAY_BOOT_TS, 1)
        if is_adm:
            snap["recent_domain_events"] = list_recent_domain_events(25)
        else:
            # Redact exact row details for non-admin public summary while showing clean architecture health
            snap["recent_domain_events"] = []
        return jsonify(snap), 200

    @app.route("/api/microservices/event-bus/test", methods=["POST"])
    def gateway_microservices_event_bus_test():
        if not session.get("user_id"):
            return jsonify({"ok": False, "require_login": True, "error": "Cần đăng nhập Quản trị viên (Admin)!"}), 401
        if not _is_current_session_admin():
            return jsonify({"ok": False, "forbidden": True, "error": "Chỉ Admin mới có quyền phát sự kiện kiểm tra Event Bus!"}), 403
        body = request.get_json(silent=True) or {}
        ev_name = str(body.get("event_name") or "MICROSERVICE_HEALTH_PING").strip()
        ev_id = publish_domain_event(
            ev_name,
            source_service="api_gateway",
            payload={"triggered_by_uid": session.get("user_id"), "note": body.get("note") or "Kiểm tra liên thông Event Bus"},
            target_service="*",
        )
        return jsonify({
            "ok": ev_id > 0,
            "event_id": ev_id,
            "event_name": ev_name,
            "recent_events": list_recent_domain_events(10),
        }), 200

    @app.after_request
    def _gateway_emit_cross_service_domain_events(response):
        try:
            if request.method == "POST" and response.status_code in (200, 201):
                hook = _CROSS_SERVICE_EVENT_HOOKS.get(request.path)
                if hook:
                    ev_name, src_svc, dst_svc = hook
                    publish_domain_event(
                        ev_name,
                        source_service=src_svc,
                        payload={"path": request.path, "status": response.status_code},
                        target_service=dst_svc,
                    )
        except Exception:
            pass
        return response
