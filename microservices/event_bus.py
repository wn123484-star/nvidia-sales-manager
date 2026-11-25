# -*- coding: utf-8 -*-
"""
microservices/event_bus.py
============================================================================
NEXORA V20.0 — MICROSERVICE DOMAIN EVENT BUS & AUDIT TRAIL
============================================================================
Cơ chế giao tiếp hướng sự kiện (Event-Driven Pub/Sub) giữa 08 Microservices,
lưu vết bền vững vào bảng `microservice_domain_events` thuộc `08_admin_ops_security.db`.
============================================================================
"""
import json
import threading
import time
from database.multi_db_manager import get_isolated_service_db

_SUBSCRIBERS_LOCK = threading.Lock()
_SUBSCRIBERS = {}


def subscribe_domain_event(event_name: str, handler_fn):
    with _SUBSCRIBERS_LOCK:
        _SUBSCRIBERS.setdefault(event_name, []).append(handler_fn)


def publish_domain_event(event_name: str, source_service: str, payload: dict = None, target_service: str = "*") -> int:
    now_s = time.strftime("%Y-%m-%d %H:%M:%S")
    payload_str = json.dumps(payload or {}, ensure_ascii=False)
    event_id = 0
    conn = None
    try:
        conn = get_isolated_service_db("svc_admin_ops")
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO microservice_domain_events
                (event_name, source_service, target_service, payload_json, status, created_at)
            VALUES (?, ?, ?, ?, 'DELIVERED', ?)
            """,
            (str(event_name), str(source_service), str(target_service), payload_str, now_s),
        )
        event_id = int(cur.lastrowid or 0)
        # Keep table bounded to latest 2,000 events so ops DB stays compact
        if event_id % 100 == 0:
            cur.execute(
                "DELETE FROM microservice_domain_events WHERE id NOT IN "
                "(SELECT id FROM microservice_domain_events ORDER BY id DESC LIMIT 2000)"
            )
        conn.commit()
    except Exception:
        pass
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

    with _SUBSCRIBERS_LOCK:
        handlers = list(_SUBSCRIBERS.get(event_name, [])) + list(_SUBSCRIBERS.get("*", []))
    for fn in handlers:
        try:
            fn(event_name=event_name, source_service=source_service, payload=payload or {}, event_id=event_id)
        except Exception:
            pass
    return event_id


def list_recent_domain_events(limit: int = 30) -> list:
    conn = None
    try:
        conn = get_isolated_service_db("svc_admin_ops")
        cur = conn.cursor()
        rows = cur.execute(
            "SELECT * FROM microservice_domain_events ORDER BY id DESC LIMIT ?",
            (max(1, min(200, int(limit or 30))),),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["payload"] = json.loads(d.get("payload_json") or "{}")
            except Exception:
                d["payload"] = {}
            out.append(d)
        return out
    except Exception:
        return []
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
