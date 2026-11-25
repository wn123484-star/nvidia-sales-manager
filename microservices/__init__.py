# -*- coding: utf-8 -*-
"""
microservices/__init__.py
Nexora Mall V20.0 — 8-Service Multi-Database Microservices Package.
"""
from database.multi_db_manager import (
    SERVICE_DB_SPECS,
    get_federated_db,
    get_isolated_service_db,
    get_multi_db_topology_snapshot,
)

__all__ = [
    "SERVICE_DB_SPECS",
    "get_federated_db",
    "get_isolated_service_db",
    "get_multi_db_topology_snapshot",
]
