# -*- coding: utf-8 -*-
"""
microservices/svc_catalog/service_app.py
Standalone Flask Microservice Factory for `svc_catalog` (Isolated DB: SERVICE_DB_SPECS['svc_catalog']['db_filename']).
"""
import os
import time
from flask import Flask, jsonify
from database.multi_db_manager import SERVICE_DB_SPECS, get_isolated_service_db, get_service_db_path
from microservices.svc_catalog.routes import register_svc_catalog_routes

_BOOT_TS = time.time()


def _install_idempotent_rule_guard():
    orig_add = Flask.add_url_rule
    if getattr(orig_add, "_nvx_idempotent", False):
        return

    def _safe_add(self, rule, endpoint=None, view_func=None, provide_automatic_options=None, **options):
        ep = endpoint or (view_func.__name__ if view_func is not None else None)
        if ep and ep in self.view_functions:
            self.view_functions.pop(ep, None)
        return orig_add(self, rule, endpoint=endpoint, view_func=view_func, provide_automatic_options=provide_automatic_options, **options)

    _safe_add._nvx_idempotent = True
    Flask.add_url_rule = _safe_add


def create_standalone_service_app() -> Flask:
    _install_idempotent_rule_guard()
    spec = SERVICE_DB_SPECS["svc_catalog"]
    svc_app = Flask("svc_catalog", static_folder=None)
    svc_app.secret_key = os.getenv("SECRET_KEY", "dev_secret_key")

    from services.home.api import bp as _bp_api_home
    svc_app.register_blueprint(_bp_api_home, url_prefix='/api/home')
    from services.product.api import bp as _bp_api_products
    svc_app.register_blueprint(_bp_api_products, url_prefix='/api/products')
    from services.compare.api import bp as _bp_api_compare
    svc_app.register_blueprint(_bp_api_compare, url_prefix='/api/compare')
    from services.pc_builder.api import bp as _bp_api_pc_builder
    svc_app.register_blueprint(_bp_api_pc_builder, url_prefix='/api/pc-builder')
    register_svc_catalog_routes(svc_app)

    # Also attach V19 / V19.5 / V19.7 upgrades & RBAC guards when standalone
    from microservices.shared_context import (
        BASE_DIR, ICONS_ROOT_DIR, ICON_SETS_MANIFEST_PATH, ICON_SLOTS_SCHEMA,
        _EMAIL_OTP_VERIFICATION_STORE, _build_virtual_card_metadata,
        _ensure_account_security_and_settings_schema, _get_direct_sqlite_conn,
        _resolve_authenticated_mobile_user, _resolve_recipient_display_name_safe,
        _send_otp_email_via_resend_engine,
    )
    from core.v19_finnal_upgrade import register_v19_finnal_upgrades
    from core.v195_shipper_bot_otp import register_v195_upgrades
    from core.v197_rbac_privacy_guard import register_v197_rbac_privacy_guards

    register_v19_finnal_upgrades(svc_app, {
        "get_conn": _get_direct_sqlite_conn,
        "icons_root_dir": ICONS_ROOT_DIR,
        "icon_manifest_path": ICON_SETS_MANIFEST_PATH,
        "icon_slots_schema": ICON_SLOTS_SCHEMA,
        "base_dir": BASE_DIR,
        "send_otp_resend": _send_otp_email_via_resend_engine,
        "ensure_acc_schema": _ensure_account_security_and_settings_schema,
        "email_otp_store": _EMAIL_OTP_VERIFICATION_STORE,
        "resolve_mobile_user": _resolve_authenticated_mobile_user,
        "build_virtual_card": _build_virtual_card_metadata,
        "resolve_recipient_name": _resolve_recipient_display_name_safe,
    })
    register_v195_upgrades(svc_app, {
        "get_conn": _get_direct_sqlite_conn,
        "send_otp_email": _send_otp_email_via_resend_engine,
    })
    register_v197_rbac_privacy_guards(svc_app, {
        "get_conn": _get_direct_sqlite_conn,
        "resolve_mobile_user": _resolve_authenticated_mobile_user,
    })

    @svc_app.route("/health", methods=["GET"])
    def _standalone_health():
        db_p = get_service_db_path("svc_catalog")
        conn = get_isolated_service_db("svc_catalog")
        try:
            ic = str(conn.execute("PRAGMA integrity_check").fetchone()[0]).lower()
            jmode = str(conn.execute("PRAGMA journal_mode").fetchone()[0]).lower()
            tbls = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()]
            total_rows = sum(int(conn.execute(f"SELECT COUNT(*) FROM [{t}]").fetchone()[0]) for t in tbls)
        finally:
            conn.close()
        return jsonify({
            "ok": ic == "ok",
            "service_id": "svc_catalog",
            "title": spec["title"],
            "port": spec["port"],
            "uptime_seconds": round(time.time() - _BOOT_TS, 2),
            "database": {
                "filename": spec["db_filename"],
                "size_kb": round(os.path.getsize(db_p) / 1024.0, 1) if os.path.isfile(db_p) else 0,
                "journal_mode": jmode,
                "integrity": ic,
                "table_count": len(tbls),
                "total_rows": total_rows,
                "tables": tbls,
            },
        }), 200

    return svc_app
