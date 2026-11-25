# -*- coding: utf-8 -*-
"""
database/multi_db_manager.py
============================================================================
NEXORA MALL V20.0 — MULTI-DATABASE MICROSERVICE STORAGE ENGINE
============================================================================
Phân hoạch triệt để 68+ bảng nghiệp vụ thành 08 Cơ sở dữ liệu SQLite WAL
vật lý độc lập (Database-per-Service) trong `database/microservices/`:
  01_identity_auth.db            -> svc_identity    (Port 8101)
  02_catalog_market.db           -> svc_catalog     (Port 8102)
  03_orders_logistics.db         -> svc_orders      (Port 8103)
  04_payment_finance.db          -> svc_payment     (Port 8104)
  05_promotions_gamification.db  -> svc_engagement  (Port 8105)
  06_warranty_aftersales.db      -> svc_warranty    (Port 8106)
  07_support_arbitration.db      -> svc_arbitration (Port 8107)
  08_admin_ops_security.db       -> svc_admin_ops   (Port 8108)

Hỗ trợ đồng thời 2 chế độ kết nối:
1. `get_isolated_service_db(service_id)`: Kết nối ĐỘC LẬP chỉ mở đúng 1 file
   `.db` của riêng Microservice đó (chuẩn cô lập dữ liệu vật lý 100%).
2. `get_federated_db()`: Kết nối Liên bang (Federated Gateway Connection) trên
   `00_gateway_federation.db` (0 bảng) có `ATTACH DATABASE` tới 8 file `.db`
   con + tự động định tuyến mọi lệnh DDL (`CREATE TABLE`, `CREATE INDEX`,
   `ALTER TABLE`, `DROP TABLE`, `PRAGMA table_info`, `sqlite_master`) về đúng
   CSDL chủ quản — đảm bảo giao dịch nguyên tử liên miền và tương thích 100%.
============================================================================
"""
import os
import re
import shutil
import sqlite3
import threading
import time
from collections import OrderedDict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_ROOT_DIR = os.path.join(BASE_DIR, "database")
MICROSERVICES_DB_DIR = os.path.join(DB_ROOT_DIR, "microservices")
BACKUPS_DB_DIR = os.path.join(DB_ROOT_DIR, "backups")
LEGACY_MONOLITH_DB_PATH = os.path.join(DB_ROOT_DIR, "nvidia_store.db")
FEDERATION_COORDINATOR_DB_PATH = os.path.join(MICROSERVICES_DB_DIR, "00_gateway_federation.db")
MIGRATION_MARKER_PATH = os.path.join(MICROSERVICES_DB_DIR, "_v20_multi_db_migrated.json")

SERVICE_DB_SPECS = OrderedDict([
    ("svc_identity", {
        "service_id": "svc_identity",
        "schema_alias": "svc_identity",
        "title": "Identity, Auth, OTP & Legal Service",
        "port": 8101,
        "db_filename": "01_identity_auth.db",
        "route_prefixes": ["/api/auth", "/api/account", "/api/legal"],
        "tables": [
            "users", "user_addresses", "account_security_otps",
            "mobile_smart_otp_sessions", "claimed_welcome_bonuses",
            "legal_clauses", "legal_clause_history", "legal_terms_versions",
            "legal_user_acceptances", "legal_email_logs",
        ],
    }),
    ("svc_catalog", {
        "service_id": "svc_catalog",
        "schema_alias": "svc_catalog",
        "title": "Product Catalog, Market Tracker & PC Builder Service",
        "port": 8102,
        "db_filename": "02_catalog_market.db",
        "route_prefixes": ["/api/home", "/api/products", "/api/market-tracker", "/api/pc-builder", "/api/compare", "/api/algorithms"],
        "tables": [
            "products", "product_reviews", "product_media_gallery",
            "product_policy_history", "product_price_history",
            "market_price_history", "user_price_watchlist", "user_favorites",
            "seller_custom_seeds", "search_suggestion_config",
            "events", "platform_events", "seasonal_events",
        ],
    }),
    ("svc_orders", {
        "service_id": "svc_orders",
        "schema_alias": "svc_orders",
        "title": "Cart, Orders, Dual-Shipper & NVX Logistics Service",
        "port": 8103,
        "db_filename": "03_orders_logistics.db",
        "route_prefixes": ["/api/orders", "/api/tracking", "/api/order-tracking", "/api/shipping", "/api/shipper", "/api/seller"],
        "tables": [
            "user_cart_items", "orders", "order_items", "shippers",
        ],
    }),
    ("svc_payment", {
        "service_id": "svc_payment",
        "schema_alias": "svc_payment",
        "title": "Nexora Pay Wallet, 2-Step QR Escrow & Robin Hood Finance Service",
        "port": 8104,
        "db_filename": "04_payment_finance.db",
        "route_prefixes": ["/api/payment", "/api/finance"],
        "tables": [
            "bank_transactions", "qr_payment_sessions",
            "platform_finance_policies", "platform_fund_ledger",
            "user_bank_wallets",
        ],
    }),
    ("svc_engagement", {
        "service_id": "svc_engagement",
        "schema_alias": "svc_engagement",
        "title": "Vouchers, Escrow Auctions, Minigame, Farm & Streak Service",
        "port": 8105,
        "db_filename": "05_promotions_gamification.db",
        "route_prefixes": ["/api/vouchers", "/api/auctions", "/api/minigame", "/api/rfq"],
        "tables": [
            "vouchers", "user_vouchers", "auctions", "auction_bids",
            "rfq_requests", "rfq_quotes", "farm_plots", "user_farm_plots",
            "farm_seed_inventory", "wheel_spin_history", "reflex_arena_scores",
            "user_daily_checkins", "user_missions", "login_streak_logs",
        ],
    }),
    ("svc_warranty", {
        "service_id": "svc_warranty",
        "schema_alias": "svc_warranty",
        "title": "Electronic Warranty 4-Block SHA-256 & AI Trade-In Service",
        "port": 8106,
        "db_filename": "06_warranty_aftersales.db",
        "route_prefixes": ["/api/warranty", "/api/blockchain", "/api/trade-in"],
        "tables": [
            "user_hardware_garage", "warranty_service_bookings",
            "trade_in_evaluations",
        ],
    }),
    ("svc_arbitration", {
        "service_id": "svc_arbitration",
        "schema_alias": "svc_arbitration",
        "title": "3-Party Arbitration Court, Store Chat, Cat AI & Notifications Service",
        "port": 8107,
        "db_filename": "07_support_arbitration.db",
        "route_prefixes": ["/api/cat-assistant"],
        "tables": [
            "disputes", "dispute_messages", "dispute_timeline_logs",
            "dispute_workflows", "dispute_evidences",
            "store_chat_sessions", "store_chat_messages", "cat_chat_history",
            "user_notifications", "mobile_user_notifications",
        ],
    }),
    ("svc_admin_ops", {
        "service_id": "svc_admin_ops",
        "schema_alias": "svc_admin_ops",
        "title": "Admin Ops, SOC 25-Shields, Icon Studio, Ecosystem Bot & QA Engine",
        "port": 8108,
        "db_filename": "08_admin_ops_security.db",
        "route_prefixes": ["/api/admin", "/api/admin-dispute", "/api/settings", "/api/microservices"],
        "tables": [
            "system_settings", "ai_settings", "ai_logs",
            "security_shields_config", "security_blocked_ips",
            "security_intrusion_logs", "security_audit_logs",
            "ecosystem_bot_config", "ecosystem_bot_logs", "bot_user_journeys",
            "qa_bug_matrix", "tester_telemetry_logs", "user_behavior_logs",
            "microservice_domain_events",
        ],
    }),
])

# Build fast table -> service_id lookup
TABLE_TO_SERVICE_MAP = {}
for _sid, _spec in SERVICE_DB_SPECS.items():
    for _t in _spec["tables"]:
        TABLE_TO_SERVICE_MAP[_t.lower()] = _sid

_PREFIX_RULES = [
    (("user_address", "account_security", "mobile_smart_otp", "legal_", "claimed_"), "svc_identity"),
    (("product_", "market_", "seller_custom", "search_suggest", "seasonal_event", "platform_event"), "svc_catalog"),
    (("order_", "shipper", "user_cart"), "svc_orders"),
    (("bank_", "qr_payment", "platform_finance", "platform_fund", "wallet_"), "svc_payment"),
    (("voucher", "auction", "rfq_", "farm_", "wheel_", "reflex_", "user_daily_checkin", "login_streak", "user_mission"), "svc_engagement"),
    (("warranty_", "trade_in", "user_hardware"), "svc_warranty"),
    (("dispute", "store_chat", "cat_chat", "user_notification", "mobile_user_notification"), "svc_arbitration"),
    (("security_", "ecosystem_bot", "ai_", "system_setting", "qa_", "tester_", "microservice_"), "svc_admin_ops"),
]


def resolve_service_for_table(table_name: str) -> str:
    t = (table_name or "").strip().strip('"`[]').lower()
    if t in TABLE_TO_SERVICE_MAP:
        return TABLE_TO_SERVICE_MAP[t]
    for prefixes, sid in _PREFIX_RULES:
        if any(t.startswith(p) for p in prefixes):
            return sid
    return "svc_admin_ops"


def get_service_db_path(service_id: str) -> str:
    spec = SERVICE_DB_SPECS.get(service_id)
    if not spec:
        raise KeyError(f"Unknown microservice_id: {service_id}")
    os.makedirs(MICROSERVICES_DB_DIR, exist_ok=True)
    return os.path.join(MICROSERVICES_DB_DIR, spec["db_filename"])


# ---------------------------------------------------------------------------
# SQL REWRITER FOR FEDERATED CONNECTIONS (DDL / PRAGMA / INTROSPECTION)
# ---------------------------------------------------------------------------
_RE_CREATE_TABLE = re.compile(
    r"^(\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?)"
    r"([\"`\[]?[A-Za-z_][A-Za-z0-9_]*[\"`\]]?)(\s*\()",
    re.I,
)
_RE_CREATE_INDEX = re.compile(
    r"^(\s*CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?)"
    r"([\"`\[]?[A-Za-z_][A-Za-z0-9_]*[\"`\]]?)"
    r"(\s+ON\s+)([\"`\[]?[A-Za-z_][A-Za-z0-9_]*[\"`\]]?)",
    re.I,
)
_RE_ALTER_TABLE = re.compile(
    r"^(\s*ALTER\s+TABLE\s+)([\"`\[]?[A-Za-z_][A-Za-z0-9_]*[\"`\]]?)(\s+)",
    re.I,
)
_RE_DROP_TABLE = re.compile(
    r"^(\s*DROP\s+TABLE\s+(?:IF\s+EXISTS\s+)?)([\"`\[]?[A-Za-z_][A-Za-z0-9_]*[\"`\]]?)",
    re.I,
)
_RE_PRAGMA_TABLE_INFO = re.compile(
    r"^\s*PRAGMA\s+table_info\s*\(\s*([\"`\[]?[A-Za-z_][A-Za-z0-9_]*[\"`\]]?)\s*\)\s*;?\s*$",
    re.I,
)
_RE_SQLITE_MASTER = re.compile(r"(?<![.\w])sqlite_master\b", re.I)

_SQLITE_MASTER_UNION = (
    "("
    + " UNION ALL ".join(
        f"SELECT type, name, tbl_name, rootpage, sql FROM {sid}.sqlite_master"
        for sid in SERVICE_DB_SPECS.keys()
    )
    + ")"
)


def rewrite_federated_sql(sql: str) -> str:
    if not isinstance(sql, str):
        return sql
    s = sql.lstrip()
    if not s:
        return sql
    head = s[:28].upper()

    if head.startswith("CREATE"):
        if head.startswith("CREATE TEMP") or head.startswith("CREATE TEMPORARY"):
            return sql
        m_ct = _RE_CREATE_TABLE.match(sql)
        if m_ct:
            raw_tbl = m_ct.group(2)
            sid = resolve_service_for_table(raw_tbl)
            return f"{m_ct.group(1)}{sid}.{raw_tbl}{m_ct.group(3)}{sql[m_ct.end():]}"
        m_ci = _RE_CREATE_INDEX.match(sql)
        if m_ci:
            idx_name = m_ci.group(2)
            raw_tbl = m_ci.group(4)
            sid = resolve_service_for_table(raw_tbl)
            return f"{m_ci.group(1)}{sid}.{idx_name}{m_ci.group(3)}{raw_tbl}{sql[m_ci.end():]}"

    elif head.startswith("ALTER"):
        m_at = _RE_ALTER_TABLE.match(sql)
        if m_at:
            raw_tbl = m_at.group(2)
            sid = resolve_service_for_table(raw_tbl)
            return f"{m_at.group(1)}{sid}.{raw_tbl}{m_at.group(3)}{sql[m_at.end():]}"

    elif head.startswith("DROP"):
        m_dt = _RE_DROP_TABLE.match(sql)
        if m_dt:
            raw_tbl = m_dt.group(2)
            sid = resolve_service_for_table(raw_tbl)
            return f"{m_dt.group(1)}{sid}.{raw_tbl}{sql[m_dt.end():]}"

    elif head.startswith("PRAGMA"):
        m_pi = _RE_PRAGMA_TABLE_INFO.match(sql)
        if m_pi:
            raw_tbl = m_pi.group(1)
            sid = resolve_service_for_table(raw_tbl)
            return f"PRAGMA {sid}.table_info({raw_tbl})"

    if "sqlite_master" in sql.lower():
        return _RE_SQLITE_MASTER.sub(_SQLITE_MASTER_UNION, sql)

    return sql


class MultiDbCursor(sqlite3.Cursor):
    def execute(self, sql, parameters=()):
        rewritten = rewrite_federated_sql(sql)
        # Check integrity across all 8 microservice DBs if PRAGMA integrity_check is called
        if isinstance(rewritten, str) and rewritten.strip().upper().rstrip(";") == "PRAGMA INTEGRITY_CHECK":
            for sid in SERVICE_DB_SPECS.keys():
                super().execute(f"PRAGMA {sid}.integrity_check")
                r = super().fetchone()
                if not r or str(r[0]).lower() != "ok":
                    return super().execute(f"PRAGMA {sid}.integrity_check")
            return super().execute("SELECT 'ok' AS integrity_check")
        if isinstance(rewritten, str) and rewritten.strip().upper().rstrip(";") == "PRAGMA JOURNAL_MODE":
            return super().execute("PRAGMA svc_identity.journal_mode")
        return super().execute(rewritten, parameters)

    def executemany(self, sql, seq_of_parameters):
        return super().executemany(rewrite_federated_sql(sql), seq_of_parameters)

    def executescript(self, sql_script):
        # Split simple semicolon statements if needed or run per-statement rewrite
        stmts = [st.strip() for st in str(sql_script or "").split(";") if st.strip()]
        for st in stmts:
            self.execute(st)
        return self


class MultiDbFederatedConnection(sqlite3.Connection):
    def cursor(self, factory=MultiDbCursor):
        return super().cursor(factory)

    def execute(self, sql, parameters=()):
        cur = self.cursor()
        return cur.execute(sql, parameters)

    def executemany(self, sql, seq_of_parameters):
        cur = self.cursor()
        return cur.executemany(sql, seq_of_parameters)

    def executescript(self, sql_script):
        cur = self.cursor()
        return cur.executescript(sql_script)


# ---------------------------------------------------------------------------
# ONE-TIME AUTOMATIC MIGRATION FROM MONOLITH nvidia_store.db -> 8 SERVICE DBS
# ---------------------------------------------------------------------------
_MIGRATION_LOCK = threading.Lock()
_MIGRATION_DONE = False


def _configure_single_sqlite_file(db_path: str):
    conn = sqlite3.connect(db_path, timeout=25.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA busy_timeout=15000")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA foreign_keys=OFF")
    except Exception:
        pass
    return conn


def ensure_multi_db_initialized_and_migrated():
    """
    Initialize all 8 dedicated microservice SQLite WAL databases and migrate
    all tables + rows + indexes from legacy `nvidia_store.db` once safely.
    """
    global _MIGRATION_DONE
    if _MIGRATION_DONE:
        return
    with _MIGRATION_LOCK:
        if _MIGRATION_DONE:
            return
        os.makedirs(MICROSERVICES_DB_DIR, exist_ok=True)
        os.makedirs(BACKUPS_DB_DIR, exist_ok=True)

        # Ensure all 8 physical .db files + coordinator exist in WAL mode
        c_coord = _configure_single_sqlite_file(FEDERATION_COORDINATOR_DB_PATH)
        c_coord.close()
        for sid in SERVICE_DB_SPECS.keys():
            c_svc = _configure_single_sqlite_file(get_service_db_path(sid))
            if sid == "svc_admin_ops":
                c_svc.execute(
                    """
                    CREATE TABLE IF NOT EXISTS microservice_domain_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        event_name TEXT NOT NULL,
                        source_service TEXT NOT NULL,
                        target_service TEXT DEFAULT '*',
                        payload_json TEXT DEFAULT '{}',
                        status TEXT DEFAULT 'DELIVERED',
                        created_at TEXT NOT NULL
                    )
                    """
                )
                c_svc.commit()
            c_svc.close()

        # Migrate from legacy monolith DB if not yet migrated
        if os.path.isfile(LEGACY_MONOLITH_DB_PATH) and not os.path.isfile(MIGRATION_MARKER_PATH):
            backup_copy = os.path.join(BACKUPS_DB_DIR, "nvidia_store_monolith_v197_backup.db")
            if not os.path.isfile(backup_copy):
                try:
                    shutil.copy2(LEGACY_MONOLITH_DB_PATH, backup_copy)
                except Exception:
                    pass

            src_conn = sqlite3.connect(LEGACY_MONOLITH_DB_PATH, timeout=25.0)
            src_cur = src_conn.cursor()
            src_tables = src_cur.execute(
                "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            src_indexes = src_cur.execute(
                "SELECT name, tbl_name, sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            src_conn.close()

            migrated_summary = {}
            # Group tables by target microservice
            grouped = {sid: [] for sid in SERVICE_DB_SPECS.keys()}
            for t_name, t_sql in src_tables:
                if not t_sql:
                    continue
                target_sid = resolve_service_for_table(t_name)
                grouped[target_sid].append((t_name, t_sql))

            for sid, tbl_list in grouped.items():
                dst_path = get_service_db_path(sid)
                dst_conn = _configure_single_sqlite_file(dst_path)
                dst_cur = dst_conn.cursor()
                dst_cur.execute("ATTACH DATABASE ? AS legacy_src", (LEGACY_MONOLITH_DB_PATH,))
                migrated_summary[sid] = []

                for t_name, t_sql in tbl_list:
                    # Ensure CREATE TABLE IF NOT EXISTS
                    safe_sql = re.sub(
                        r"^\s*CREATE\s+TABLE\s+(?!IF\s+NOT\s+EXISTS)",
                        "CREATE TABLE IF NOT EXISTS ",
                        t_sql,
                        count=1,
                        flags=re.I,
                    )
                    try:
                        dst_cur.execute(safe_sql)
                        existing_cnt = dst_cur.execute(f"SELECT COUNT(*) FROM main.[{t_name}]").fetchone()[0]
                        if existing_cnt == 0:
                            dst_cur.execute(f"INSERT OR IGNORE INTO main.[{t_name}] SELECT * FROM legacy_src.[{t_name}]")
                        final_cnt = dst_cur.execute(f"SELECT COUNT(*) FROM main.[{t_name}]").fetchone()[0]
                        migrated_summary[sid].append({"table": t_name, "rows": final_cnt})
                    except Exception:
                        pass

                # Recreate indexes belonging to tables of this microservice
                owned_names = {t[0].lower() for t in tbl_list}
                for idx_name, tbl_n, idx_sql in src_indexes:
                    if tbl_n.lower() in owned_names and idx_sql:
                        safe_idx = re.sub(
                            r"^\s*CREATE\s+(UNIQUE\s+)?INDEX\s+(?!IF\s+NOT\s+EXISTS)",
                            r"CREATE \1INDEX IF NOT EXISTS ",
                            idx_sql,
                            count=1,
                            flags=re.I,
                        )
                        try:
                            dst_cur.execute(safe_idx)
                        except Exception:
                            pass

                dst_conn.commit()
                try:
                    dst_cur.execute("DETACH DATABASE legacy_src")
                except Exception:
                    pass
                dst_conn.close()

            import json
            with open(MIGRATION_MARKER_PATH, "w", encoding="utf-8") as mf:
                json.dump(
                    {
                        "migrated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "services": migrated_summary,
                    },
                    mf,
                    ensure_ascii=False,
                    indent=2,
                )

        _MIGRATION_DONE = True


# ---------------------------------------------------------------------------
# PUBLIC CONNECTION FACTORIES
# ---------------------------------------------------------------------------
def get_isolated_service_db(service_id: str) -> sqlite3.Connection:
    """
    Open a strictly isolated SQLite WAL connection to ONLY the specified
    microservice's own physical `.db` file (Zero cross-DB attachment).
    """
    ensure_multi_db_initialized_and_migrated()
    db_path = get_service_db_path(service_id)
    return _configure_single_sqlite_file(db_path)


def get_federated_db() -> MultiDbFederatedConnection:
    """
    Open a Federated Multi-DB Connection attaching all 8 dedicated microservice
    WAL databases onto an empty coordinator (`00_gateway_federation.db`).
    Every table read/write hits its authoritative microservice `.db` file!
    """
    ensure_multi_db_initialized_and_migrated()
    conn = sqlite3.connect(
        FEDERATION_COORDINATOR_DB_PATH,
        timeout=25.0,
        factory=MultiDbFederatedConnection,
    )
    conn.row_factory = sqlite3.Row
    sqlite3.Connection.execute(conn, "PRAGMA busy_timeout=15000")
    sqlite3.Connection.execute(conn, "PRAGMA foreign_keys=OFF")
    for sid, spec in SERVICE_DB_SPECS.items():
        p = get_service_db_path(sid)
        sqlite3.Connection.execute(conn, f"ATTACH DATABASE ? AS {spec['schema_alias']}", (p,))
    return conn


def get_multi_db_topology_snapshot() -> dict:
    """Inspect live physical file size, tables, and row counts across all 8 DBs."""
    ensure_multi_db_initialized_and_migrated()
    services_out = []
    total_tables = 0
    total_rows = 0
    total_bytes = 0

    for sid, spec in SERVICE_DB_SPECS.items():
        db_p = get_service_db_path(sid)
        sz = os.path.getsize(db_p) if os.path.isfile(db_p) else 0
        total_bytes += sz
        c = _configure_single_sqlite_file(db_p)
        cur = c.cursor()
        jmode = str(cur.execute("PRAGMA journal_mode").fetchone()[0]).lower()
        tbl_rows = cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        tbl_stats = []
        svc_row_sum = 0
        for tr in tbl_rows:
            tn = tr[0]
            try:
                rc = int(cur.execute(f"SELECT COUNT(*) FROM [{tn}]").fetchone()[0])
            except Exception:
                rc = 0
            svc_row_sum += rc
            tbl_stats.append({"table": tn, "rows": rc})
        c.close()

        total_tables += len(tbl_stats)
        total_rows += svc_row_sum
        services_out.append({
            "service_id": sid,
            "title": spec["title"],
            "port": spec["port"],
            "db_filename": spec["db_filename"],
            "db_size_bytes": sz,
            "db_size_kb": round(sz / 1024.0, 1),
            "journal_mode": jmode,
            "route_prefixes": spec["route_prefixes"],
            "table_count": len(tbl_stats),
            "total_rows": svc_row_sum,
            "tables": tbl_stats,
        })

    # Verify coordinator has 0 business tables
    c0 = _configure_single_sqlite_file(FEDERATION_COORDINATOR_DB_PATH)
    coord_tbls = [
        r[0] for r in c0.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
    ]
    c0.close()

    return {
        "architecture": "Multi-Database Microservices (8 Bounded-Context SQLite WAL DBs)",
        "service_count": len(services_out),
        "total_tables_across_services": total_tables,
        "total_rows_across_services": total_rows,
        "total_storage_kb": round(total_bytes / 1024.0, 1),
        "coordinator_business_tables": len(coord_tbls),
        "services": services_out,
    }
