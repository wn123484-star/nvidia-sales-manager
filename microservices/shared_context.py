# -*- coding: utf-8 -*-
import builtins
import hashlib
import io
import json
import math
import os
import random
import re
import secrets
import shutil
import sqlite3
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
import flask
from flask import Flask, Response, current_app, jsonify, redirect, request, send_file, send_from_directory, session
from database.multi_db_manager import (
    SERVICE_DB_SPECS,
    get_federated_db,
    get_isolated_service_db,
    get_multi_db_topology_snapshot,
    get_service_db_path,
)
from microservices.event_bus import publish_domain_event

from microservices.common.core_state import *
from microservices.common.catalog_seed import *
from microservices.common.resend_streak_helpers import *
from microservices.common.logistics_market_helpers import *
from microservices.common.mobile_v18_helpers import *

# Explicitly export private underscore symbols for domain route modules
from microservices.common.core_state import (
    _get_direct_sqlite_conn, _load_admin_control_state, _save_admin_control_state,
    _ensure_icon_sets_directories_and_manifest, _save_icon_sets_manifest,
    _resolve_slot_custom_file_path, _build_default_slot_svg_xml,
    _REALTIME_PAYMENT_TRACKER, _execute_guaranteed_wallet_or_qr_transaction,
    _RUNTIME_SERVER_LOG_BUFFER, _append_structured_server_log,
)
from microservices.common.catalog_seed import (
    _build_24_official_stores_catalog, _build_120_diverse_products_catalog,
    _build_6_campaigns_events_catalog, _build_9_campaigns_events_catalog,
    _auto_boot_seed_v80_catalog_once,
)
from microservices.common.resend_streak_helpers import (
    _ensure_user_checkin_columns, _resolve_user_discount_reward_state,
    _build_streak_schedule_for_state, _issue_product_slash_voucher,
    _EMAIL_OTP_VERIFICATION_STORE, _is_clean_ascii_resend_key,
    _resolve_clean_resend_config, _resolve_recipient_display_name_safe,
    _build_resend_otp_html_template, _build_light_theme_no_icon_otp_html,
    _send_otp_email_via_resend_engine, _ensure_user_streak_columns,
)
from microservices.common.logistics_market_helpers import (
    _ensure_stage2_qr_and_logistics_schema, _parse_clean_token,
    _resolve_qr_session_details, _build_nvx_order_lifecycle_payload,
    _ensure_stage3_market_tracker_schema, _resolve_normalized_watch_user_key,
    _ensure_30day_price_history_for_product, _build_watchlist_payload_for_user,
    _ensure_stage4_auctions_and_reflex_schema, _compute_live_auction_dict,
    _resolve_bidder_user, _ensure_stage5_rfq_and_blockchain_schema,
    _build_rfq_requests_list_payload,
)
from microservices.common.mobile_v18_helpers import (
    _load_claimed_google_bonuses_set, _save_claimed_google_bonus_email,
    _resolve_real_google_client_id, _get_nexora_theme_state,
    _save_nexora_theme_state, _is_admin_user_row, _build_virtual_card_metadata,
    _ensure_account_security_and_settings_schema, _build_4block_sha256_chain,
    _sync_and_get_user_hardware_garage, _push_mobile_notification_row,
    _resolve_authenticated_mobile_user, _build_enriched_mobile_bridge_payload,
    _render_root_error_page, _ensure_nexora_v18_backend_schema,
    _boot_nexora_v18_schema_on_startup, _resolve_gemini_api_key_from_env,
)
