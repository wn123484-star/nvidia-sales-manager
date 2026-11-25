# -*- coding: utf-8 -*-
"""
app.py — NEXORA MALL V20.0 MODULAR API GATEWAY & 8-MICROSERVICE COMPOSER
===============================================================================
Kiến trúc Microservice Đa Cơ Sở Dữ Liệu (Database-per-Service, 08 SQLite WAL DBs):
  01) svc_identity    -> database/microservices/01_identity_auth.db        (:8101)
  02) svc_catalog     -> database/microservices/02_catalog_market.db       (:8102)
  03) svc_orders      -> database/microservices/03_orders_logistics.db     (:8103)
  04) svc_payment     -> database/microservices/04_payment_finance.db      (:8104)
  05) svc_engagement  -> database/microservices/05_promotions_gamification.db (:8105)
  06) svc_warranty    -> database/microservices/06_warranty_aftersales.db  (:8106)
  07) svc_arbitration -> database/microservices/07_support_arbitration.db  (:8107)
  08) svc_admin_ops   -> database/microservices/08_admin_ops_security.db   (:8108)
===============================================================================
"""
import builtins
import os
import sys
from flask import Flask, Response, current_app

from database.multi_db_manager import ensure_multi_db_initialized_and_migrated
from microservices.shared_context import (
    ADMIN_STATE_FILE,
    BASE_DIR,
    DATA_JSON_DIR,
    DB_DIR,
    DB_PATH,
    ICON_SETS_MANIFEST_PATH,
    ICON_SLOTS_SCHEMA,
    ICONS_ROOT_DIR,
    _EMAIL_OTP_VERIFICATION_STORE,
    _build_virtual_card_metadata,
    _ensure_account_security_and_settings_schema,
    _get_direct_sqlite_conn,
    _resolve_authenticated_mobile_user,
    _resolve_recipient_display_name_safe,
    _send_otp_email_via_resend_engine,
    sync_events_and_vouchers_from_data_json,
)

builtins.current_app = current_app
builtins.Response = Response
builtins.sync_events_and_vouchers_from_data_json = sync_events_and_vouchers_from_data_json


def _install_idempotent_flask_url_rule():
    orig_add_url_rule = Flask.add_url_rule
    if getattr(orig_add_url_rule, "_nvx_idempotent", False):
        return

    def _safe_idempotent_add_url_rule(self, rule, endpoint=None, view_func=None, provide_automatic_options=None, **options):
        eff_endpoint = endpoint or (view_func.__name__ if view_func is not None else None)
        if eff_endpoint and eff_endpoint in self.view_functions:
            self.view_functions.pop(eff_endpoint, None)
        return orig_add_url_rule(
            self, rule, endpoint=endpoint, view_func=view_func,
            provide_automatic_options=provide_automatic_options, **options,
        )

    _safe_idempotent_add_url_rule._nvx_idempotent = True
    Flask.add_url_rule = _safe_idempotent_add_url_rule


def create_gateway_app() -> Flask:
    ensure_multi_db_initialized_and_migrated()
    _install_idempotent_flask_url_rule()

    from core.server import create_app
    gateway_app = create_app()

    if "services.settings.api" in sys.modules:
        sys.modules["services.settings.api"].current_app = current_app
        sys.modules["services.settings.api"].Response = Response
        sys.modules["services.settings.api"].sync_events_and_vouchers_from_data_json = sync_events_and_vouchers_from_data_json

    # Mount all 8 Bounded-Context Microservice Domain Packages
    from microservices.svc_catalog import register_svc_catalog_routes
    from microservices.svc_identity import register_svc_identity_routes
    from microservices.svc_orders import register_svc_orders_routes
    from microservices.svc_payment import register_svc_payment_routes
    from microservices.svc_engagement import register_svc_engagement_routes
    from microservices.svc_warranty import register_svc_warranty_routes
    from microservices.svc_arbitration import register_svc_arbitration_routes
    from microservices.svc_admin_ops import register_svc_admin_ops_routes
    from microservices.gateway import register_gateway_observability_and_proxy

    register_svc_catalog_routes(gateway_app)
    register_svc_identity_routes(gateway_app)
    register_svc_orders_routes(gateway_app)
    register_svc_payment_routes(gateway_app)
    register_svc_engagement_routes(gateway_app)
    register_svc_warranty_routes(gateway_app)
    register_svc_arbitration_routes(gateway_app)
    register_svc_admin_ops_routes(gateway_app)
    register_gateway_observability_and_proxy(gateway_app)

    # Layer V19.0, V19.5, V19.7 RBAC/Privacy Guards & Honest QA 1000+ Suite
    from core.v19_finnal_upgrade import register_v19_finnal_upgrades
    from core.v195_shipper_bot_otp import register_v195_upgrades
    from core.v205_realtime_market_simulator import register_v205_realtime_market_simulator
    from core.v197_rbac_privacy_guard import register_v197_rbac_privacy_guards
    from core.v208_anti_spam_abuse_guard import register_v208_anti_spam_abuse_guard
    from core.qa_1000_engine import register_qa_1000_routes

    register_v19_finnal_upgrades(gateway_app, {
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
    register_v195_upgrades(gateway_app, {
        "get_conn": _get_direct_sqlite_conn,
        "send_otp_email": _send_otp_email_via_resend_engine,
    })
    register_v205_realtime_market_simulator(gateway_app, _get_direct_sqlite_conn)
    register_v197_rbac_privacy_guards(gateway_app, {
        "get_conn": _get_direct_sqlite_conn,
        "resolve_mobile_user": _resolve_authenticated_mobile_user,
    })
    register_v208_anti_spam_abuse_guard(gateway_app, _get_direct_sqlite_conn)
    register_qa_1000_routes(gateway_app, _get_direct_sqlite_conn, BASE_DIR)
    return gateway_app


app = create_gateway_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    gw_mode = os.environ.get("NEXORA_GATEWAY_MODE", "unified").upper()
    print("=" * 72, flush=True)
    print(f"NEXORA V20.0 API GATEWAY ({gw_mode} | 8 MICROSERVICE DBs): http://127.0.0.1:{port}", flush=True)
    print("=" * 72, flush=True)
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False, threaded=True)
