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

from microservices.common.core_state import (
    BASE_DIR, DATA_JSON_DIR, DB_DIR, DB_PATH, ADMIN_STATE_FILE,
    _load_admin_control_state, _save_admin_control_state, _get_direct_sqlite_conn,
)


def _build_24_official_stores_catalog():
    return [
        {"id": 2, "username": "asus_rog_mall", "store_name": "ASUS ROG Official Flagship Mall", "company_name": "ASUS Technology Vietnam", "email": "rog.mall@asus.vn", "phone": "18006588", "shop_tier": "mall", "verified_tick": 1, "brand": "ASUS ROG", "specialty": "Card đồ họa ROG Strix, Laptop Gaming & Màn hình OLED"},
        {"id": 3, "username": "msi_gaming_vn", "store_name": "MSI Gaming Vietnam Official", "company_name": "MSI Computer Vietnam", "email": "flagship@msi.vn", "phone": "02838123456", "shop_tier": "mall", "verified_tick": 1, "brand": "MSI", "specialty": "VGA GeForce RTX Gaming X, Mainboard MEG/MAG & Laptop Raider"},
        {"id": 4, "username": "gigabyte_aorus_mall", "store_name": "GIGABYTE AORUS Flagship Store", "company_name": "Gigabyte Technology VN", "email": "aorus@gigabyte.vn", "phone": "02437654321", "shop_tier": "mall", "verified_tick": 1, "brand": "GIGABYTE", "specialty": "VGA AORUS Master, Bo mạch chủ Z890/X870 & Nguồn ATX 3.1"},
        {"id": 5, "username": "nvidia_geforce_hub", "store_name": "NVIDIA GeForce Founders Official", "company_name": "NVIDIA Partner Network VN", "email": "founders@nvidia.vn", "phone": "18001122", "shop_tier": "mall", "verified_tick": 1, "brand": "NVIDIA", "specialty": "GPU RTX 4090/4080 Super Founders Edition & Workstation AI"},
        {"id": 6, "username": "intel_vietnam_store", "store_name": "Intel Core Ultra & NUC Official", "company_name": "Intel Authorized Distributor", "email": "core.ultra@intel.vn", "phone": "18005566", "shop_tier": "mall", "verified_tick": 1, "brand": "Intel", "specialty": "Vi xử lý Intel Core Ultra 200S, Core i9/i7 Gen 14 & Mini PC NUC"},
        {"id": 7, "username": "amd_ryzen_radeon", "store_name": "AMD Ryzen & Radeon Official Mall", "company_name": "AMD Vietnam Partner Hub", "email": "ryzen.mall@amd.vn", "phone": "18007788", "shop_tier": "mall", "verified_tick": 1, "brand": "AMD", "specialty": "CPU Ryzen 9000/7000 X3D, Card đồ họa Radeon RX 7900 XTX"},
        {"id": 8, "username": "corsair_icue_flagship", "store_name": "Corsair iCUE & Elgato Flagship", "company_name": "Corsair Components VN", "email": "icue@corsair.vn", "phone": "0909112233", "shop_tier": "mall", "verified_tick": 1, "brand": "Corsair", "specialty": "RAM Dominator DDR5, Tản nhiệt nước AIO, Nguồn RMx & Elgato"},
        {"id": 9, "username": "kingston_fury_hub", "store_name": "Kingston FURY Memory Official", "company_name": "Kingston Technology Partner", "email": "fury@kingston.vn", "phone": "0909223344", "shop_tier": "mall", "verified_tick": 1, "brand": "Kingston", "specialty": "RAM Kingston FURY Beast DDR5, SSD NVMe KC3000 & Renegade"},
        {"id": 10, "username": "samsung_memory_display", "store_name": "Samsung SSD & Odyssey Flagship", "company_name": "Samsung Electronics Vietnam", "email": "odyssey@samsung.vn", "phone": "1800588889", "shop_tier": "mall", "verified_tick": 1, "brand": "Samsung", "specialty": "SSD 990 PRO Gen4/Gen5, Màn hình cong Odyssey OLED G9"},
        {"id": 11, "username": "wd_black_sandisk", "store_name": "WD_BLACK & SanDisk Pro Store", "company_name": "Western Digital Vietnam", "email": "wdblack@westerndigital.vn", "phone": "0912334455", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "WD_BLACK", "specialty": "SSD SN850X NVMe, Ổ cứng di động SanDisk Extreme & HDD NAS"},
        {"id": 12, "username": "logitech_g_official", "store_name": "Logitech G Pro Gaming Official", "company_name": "Logitech Asia Pacific Partner", "email": "pro@logitechg.vn", "phone": "0909888777", "shop_tier": "mall", "verified_tick": 1, "brand": "Logitech G", "specialty": "Chuột Pro X Superlight 2, Phím cơ Lightspeed & Vô lăng đua xe"},
        {"id": 13, "username": "razer_chroma_store", "store_name": "Razer Chroma Flagship Store", "company_name": "Razer Gaming Gear VN", "email": "chroma@razer.vn", "phone": "0933112244", "shop_tier": "mall", "verified_tick": 1, "brand": "Razer", "specialty": "Chuột DeathAdder V3 Pro, Bàn phím Huntsman V3 & Tai nghe BlackShark"},
        {"id": 14, "username": "keychron_akko_studio", "store_name": "Keychron & Akko Custom MechKey", "company_name": "Custom Keyboard Studio VN", "email": "studio@keychron.vn", "phone": "0966554433", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "Keychron", "specialty": "Bàn phím cơ nhôm CNC Q-Pro, Akko MOD007 HE Rapid Trigger"},
        {"id": 15, "username": "steelseries_hyperx", "store_name": "SteelSeries & HyperX Esport Hub", "company_name": "Esport Arena Gear VN", "email": "esport@steelseries.vn", "phone": "0944556677", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "SteelSeries", "specialty": "Tai nghe Arctis Nova Pro, Cloud III Wireless &Bàn di chuột Esport"},
        {"id": 16, "username": "sony_audio_flagship", "store_name": "Sony Alpha & Audio Flagship", "company_name": "Sony Electronics Vietnam", "email": "audio@sony.vn", "phone": "1800588885", "shop_tier": "mall", "verified_tick": 1, "brand": "Sony", "specialty": "Tai nghe chống ồn WH-1000XM5, WF-1000XM5 & Loa SRS-XV"},
        {"id": 17, "username": "marshall_bose_sound", "store_name": "Marshall & Bose Premium Sound", "company_name": "Ash Asia Sound Partner", "email": "sound@marshall.vn", "phone": "0977112233", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "Marshall", "specialty": "Loa Bluetooth Stanmore III, Acton III & Bose QuietComfort Ultra"},
        {"id": 18, "username": "lg_ultragear_vn", "store_name": "LG UltraGear & Gram Official", "company_name": "LG Electronics Vietnam", "email": "ultragear@lg.vn", "phone": "18001503", "shop_tier": "mall", "verified_tick": 1, "brand": "LG", "specialty": "Màn hình LG UltraGear OLED 240Hz/480Hz & Laptop LG Gram"},
        {"id": 19, "username": "dell_alienware_hub", "store_name": "Dell Alienware & UltraSharp Mall", "company_name": "Dell Technologies VN", "email": "alienware@dell.vn", "phone": "1800545455", "shop_tier": "mall", "verified_tick": 1, "brand": "Dell", "specialty": "Laptop Dell XPS, Alienware m16/m18 & Màn hình đồ họa UltraSharp"},
        {"id": 20, "username": "lenovo_legion_mall", "store_name": "Lenovo Legion & ThinkPad Official", "company_name": "Lenovo Vietnam Official", "email": "legion@lenovo.vn", "phone": "18006888", "shop_tier": "mall", "verified_tick": 1, "brand": "Lenovo", "specialty": "Laptop Gaming Legion Pro 7i, ThinkPad X1 Carbon & Máy trạm"},
        {"id": 21, "username": "acer_predator_vn", "store_name": "Acer Predator & Nitro Flagship", "company_name": "Acer Vietnam Co., Ltd", "email": "predator@acer.vn", "phone": "1900969601", "shop_tier": "mall", "verified_tick": 1, "brand": "Acer", "specialty": "Laptop Predator Helios Neo, Nitro 16 & Màn hình Gaming"},
        {"id": 22, "username": "apple_mac_studio_vn", "store_name": "Mac Studio & iPad Pro Authorized", "company_name": "Apple Authorized Reseller VN", "email": "mac@nexora.vn", "phone": "18006601", "shop_tier": "mall", "verified_tick": 1, "brand": "Apple", "specialty": "MacBook Pro M4, Mac Mini M4, iPad Pro OLED & Phụ kiện Type-C"},
        {"id": 23, "username": "garmin_omron_health", "store_name": "Garmin & Omron Smart Health Mall", "company_name": "HealthTech Distribution VN", "email": "health@garmin.vn", "phone": "0933445566", "shop_tier": "mall", "verified_tick": 1, "brand": "Garmin", "specialty": "Đồng hồ thể thao Garmin Fenix/Forerunner, Máy massage & Chăm sóc sức khỏe"},
        {"id": 24, "username": "xiaomi_philips_living", "store_name": "Xiaomi & Philips Smart Living Hub", "company_name": "Smart Home Ecosystem VN", "email": "smarthome@xiaomi.vn", "phone": "0987654321", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "Xiaomi", "specialty": "Đèn bàn chống cận EyeCare, Đèn treo màn hình, Lọc không khí & Robot"},
        {"id": 25, "username": "tomtoc_peakdesign_gear", "store_name": "Tomtoc, Ugreen & Anker Tech Gear", "company_name": "Urban Tech Carry Vietnam", "email": "gear@tomtoc.vn", "phone": "0977889900", "shop_tier": "favorite_plus", "verified_tick": 1, "brand": "Tomtoc", "specialty": "Balo chống sốc Laptop 14-16 inch, Trạm sạc GaN Anker/Ugreen & Hub Type-C"}
    ]


def _build_120_diverse_products_catalog():
    """
    Khởi tạo 120 sản phẩm thuộc 76 loại sản phẩm (product_type) khác nhau,
    trải đều trên 24 Gian hàng chính hãng.
    Mỗi sản phẩm có URL Icon SVG đại diện chuẩn xác theo đúng Loại sản phẩm + Hãng + Mã màu
    để hiển thị đúng bản chất sản phẩm và phục vụ bộ lọc.
    """
    raw_specs = [
        # --- NHÓM 1: CARD ĐỒ HỌA (GPU) - 16 SẢN PHẨM / 10 LOẠI ---
        ("Card Đồ Họa ASUS ROG Strix GeForce RTX 4090 24GB GDDR6X OC", "gpu", "VGA RTX 4090 Flagship", "ASUS ROG", 2, 54990000, 32),
        ("Card Đồ Họa MSI GeForce RTX 4080 SUPER 16GB Gaming X Slim", "gpu", "VGA RTX 4080 Super", "MSI", 3, 29890000, 45),
        ("Card Đồ Họa GIGABYTE AORUS GeForce RTX 4070 Ti SUPER Master 16GB", "gpu", "VGA RTX 4070 Ti Super", "GIGABYTE", 4, 24590000, 52),
        ("Card Đồ Họa NVIDIA GeForce RTX 4070 SUPER Founders Edition 12GB", "gpu", "VGA RTX 4070 Super FE", "NVIDIA", 5, 18990000, 60),
        ("Card Đồ Họa ASUS TUF Gaming GeForce RTX 4060 Ti 16GB GDDR6", "gpu", "VGA RTX 4060 Ti 16GB", "ASUS ROG", 2, 13490000, 84),
        ("Card Đồ Họa MSI GeForce RTX 4060 Ventus 2X Black 8GB OC", "gpu", "VGA RTX 4060 8GB", "MSI", 3, 8290000, 120),
        ("Card Đồ Họa GIGABYTE GeForce RTX 3060 Gaming OC 12GB GDDR6", "gpu", "VGA RTX 3060 12GB", "GIGABYTE", 4, 7190000, 95),
        ("Card Đồ Họa AMD Radeon RX 7900 XTX Sapphire Nitro+ 24GB", "gpu", "VGA Radeon RX 7900 XTX", "AMD", 7, 26900000, 28),
        ("Card Đồ Họa AMD Radeon RX 7800 XT Steel Legend 16GB OC", "gpu", "VGA Radeon RX 7800 XT", "AMD", 7, 13990000, 44),
        ("Card Đồ Họa Workstation NVIDIA RTX 4000 Ada Generation 20GB ECC", "gpu", "VGA Đồ Họa AI Workstation", "NVIDIA", 5, 38500000, 15),
        ("Card Đồ Họa ASUS ProArt GeForce RTX 4080 SUPER 16GB Creator", "gpu", "VGA Creator ProArt", "ASUS ROG", 2, 30490000, 22),
        ("Card Đồ Họa MSI GeForce RTX 4070 SUPER Gaming X Trio White", "gpu", "VGA White Edition", "MSI", 3, 19690000, 36),
        ("Card Đồ Họa GIGABYTE GeForce RTX 4060 Aero OC 8GB White", "gpu", "VGA RTX 4060 White", "GIGABYTE", 4, 8890000, 68),
        ("Card Đồ Họa AMD Radeon RX 7600 XT Gaming OC 16GB", "gpu", "VGA Radeon RX 7600 XT", "AMD", 7, 8990000, 50),
        ("Card Đồ Họa ASUS Dual GeForce RTX 3050 6GB GDDR6 Không Nguồn Phụ", "gpu", "VGA Phổ Thông Tiết Kiệm Điện", "ASUS ROG", 2, 4890000, 110),
        ("Box Card Đồ Họa Rời eGPU ROG XG Mobile RTX 4090 Thunderbolt", "gpu", "Box eGPU Đồ Họa Rời", "ASUS ROG", 2, 42900000, 12),

        # --- NHÓM 2: VI XỬ LÝ (CPU) & AI NUC - 14 SẢN PHẨM / 9 LOẠI ---
        ("Vi Xử Lý Intel Core Ultra 9 285K (24 Nhân 24 Luồng, Tích Hợp NPU AI)", "cpu", "CPU Intel Core Ultra 9", "Intel", 6, 16990000, 40),
        ("Vi Xử Lý Intel Core Ultra 7 265K (20 Nhân 20 Luồng, Arrow Lake)", "cpu", "CPU Intel Core Ultra 7", "Intel", 6, 11490000, 55),
        ("Vi Xử Lý Intel Core i9-14900K (24 Nhân 32 Luồng, Turbo 6.0GHz)", "cpu", "CPU Intel Core i9 Gen 14", "Intel", 6, 13890000, 62),
        ("Vi Xử Lý Intel Core i7-14700K (20 Nhân 28 Luồng, Chuyên Game & Render)", "cpu", "CPU Intel Core i7 Gen 14", "Intel", 6, 9890000, 88),
        ("Vi Xử Lý Intel Core i5-14600K (14 Nhân 20 Luồng, Quốc Dân Build PC)", "cpu", "CPU Intel Core i5 Gen 14", "Intel", 6, 6990000, 115),
        ("Vi Xử Lý Intel Core i5-13400F (10 Nhân 16 Luồng, Hiệu Năng/Giá Tốt)", "cpu", "CPU Intel Core i5 Phổ Thông", "Intel", 6, 4390000, 140),
        ("Vi Xử Lý AMD Ryzen 7 9800X3D (3D V-Cache Thế Hệ 2, Vua Gaming)", "cpu", "CPU AMD Ryzen 7 X3D", "AMD", 7, 13490000, 75),
        ("Vi Xử Lý AMD Ryzen 9 9950X (16 Nhân 32 Luồng, Kiến Trúc Zen 5)", "cpu", "CPU AMD Ryzen 9 Zen 5", "AMD", 7, 16490000, 35),
        ("Vi Xử Lý AMD Ryzen 7 7800X3D (8 Nhân 16 Luồng, 96MB L3 Cache)", "cpu", "CPU AMD Ryzen 7 7800X3D", "AMD", 7, 10690000, 92),
        ("Vi Xử Lý AMD Ryzen 5 7600X (6 Nhân 12 Luồng, Socket AM5)", "cpu", "CPU AMD Ryzen 5 AM5", "AMD", 7, 5290000, 105),
        ("Vi Xử Lý Máy Trạm AMD Ryzen Threadripper 7960X (24 Nhân 48 Luồng)", "cpu", "CPU Workstation Threadripper", "AMD", 7, 41900000, 10),
        ("Mini PC ASUS NUC 14 Pro AI (Intel Core Ultra 7, Wi-Fi 7, Khung Nhôm)", "cpu", "Mini PC AI NUC", "Intel", 6, 17900000, 26),
        ("Máy Tính Nhúng AI NVIDIA Jetson Orin Nano Developer Kit 8GB", "cpu", "Bo Mạch AI Jetson Orin", "NVIDIA", 5, 13500000, 30),
        ("Vi Xử Lý AMD Ryzen 5 5600X (Socket AM4, Quốc Dân Nâng Cấp)", "cpu", "CPU AMD Ryzen 5 AM4", "AMD", 7, 3290000, 130),

        # --- NHÓM 3: BO MẠCH CHỦ (MAINBOARD), NGUỒN, TẢN NHIỆT & CASE - 16 SẢN PHẨM / 10 LOẠI ---
        ("Bo Mạch Chủ ASUS ROG Maximus Z890 Hero (Wi-Fi 7, Thunderbolt 4, DDR5)", "mainboard", "Mainboard Z890 Flagship", "ASUS ROG", 2, 17990000, 24),
        ("Bo Mạch Chủ MSI MAG Z790 Tomahawk Max WiFi DDR5", "mainboard", "Mainboard Z790 Gaming", "MSI", 3, 6890000, 65),
        ("Bo Mạch Chủ GIGABYTE X870E AORUS Pro Ice (Trắng Tinh Khôi, AM5)", "mainboard", "Mainboard X870E AM5", "GIGABYTE", 4, 9690000, 38),
        ("Bo Mạch Chủ ASUS TUF Gaming B760M-Plus WiFi II DDR5", "mainboard", "Mainboard B760M Quốc Dân", "ASUS ROG", 2, 4290000, 110),
        ("Bo Mạch Chủ MSI MAG B650M Mortar WiFi (Socket AM5, DDR5)", "mainboard", "Mainboard B650M AM5", "MSI", 3, 4990000, 82),
        ("Bo Mạch Chủ GIGABYTE B550M AORUS Elite (Socket AM4)", "mainboard", "Mainboard B550M AM4", "GIGABYTE", 4, 2590000, 95),
        ("Tản Nhiệt Nước AIO Corsair iCUE LINK H150i LCD 360mm", "mainboard", "Tản Nhiệt Nước AIO 360mm LCD", "Corsair", 8, 6990000, 42),
        ("Tản Nhiệt Nước AIO ASUS ROG Ryujin III 360 ARGB Extreme", "mainboard", "Tản Nhiệt Nước ROG Ryujin", "ASUS ROG", 2, 8990000, 28),
        ("Tản Nhiệt Khí CPU Dual-Tower 6 Ống Đồng Đen Nhám Không LED", "mainboard", "Tản Nhiệt Khí Dual-Tower", "Corsair", 8, 1290000, 90),
        ("Nguồn Máy Tính Corsair RM1000x Shift 1000W 80 Plus Gold ATX 3.1", "mainboard", "Nguồn PSU 1000W ATX 3.1", "Corsair", 8, 4890000, 54),
        ("Nguồn Máy Tính MSI MAG A850GL PCIE5 850W 80 Plus Gold Full Modular", "mainboard", "Nguồn PSU 850W PCIe 5.0", "MSI", 3, 3190000, 76),
        ("Nguồn Máy Tính GIGABYTE UD750GM 750W 80 Plus Gold", "mainboard", "Nguồn PSU 750W Gold", "GIGABYTE", 4, 2290000, 85),
        ("Vỏ Case Máy Tính Corsair 4000D Airflow Tempered Glass (Đen Tối Giản)", "mainboard", "Vỏ Case Mid-Tower Airflow", "Corsair", 8, 2390000, 64),
        ("Vỏ Case Bể Cá NZXT / Dual-Chamber Kính Cường Lực Không Trụ", "mainboard", "Vỏ Case Bể Cá Dual-Chamber", "Corsair", 8, 3490000, 48),
        ("Bộ 3 Quạt Tản Nhiệt Case Corsair iCUE LINK QX120 Magnetic Dome", "mainboard", "Quạt Tản Nhiệt Case", "Corsair", 8, 2890000, 55),
        ("Card Ghi Hình Streaming Elgato 4K X USB-C (4K144 HDR10)", "mainboard", "Card Ghi Hình Capture Card", "Corsair", 8, 6290000, 30),

        # --- NHÓM 4: RAM, SSD NVME, NAS & LƯU TRỮ - 14 SẢN PHẨM / 9 LOẠI ---
        ("RAM Desktop Corsair Dominator Titanium 64GB (2x32GB) DDR5 6600MHz", "ram", "RAM DDR5 64GB Hi-End", "Corsair", 8, 7490000, 38),
        ("RAM Desktop Kingston FURY Beast 32GB (2x16GB) DDR5 6000MHz CL30", "ram", "RAM DDR5 32GB 6000MHz", "Kingston", 9, 3190000, 125),
        ("RAM Desktop Corsair Vengeance 32GB (2x16GB) DDR5 5600MHz Đen Nhám", "ram", "RAM DDR5 Tối Giản Không LED", "Corsair", 8, 2790000, 98),
        ("RAM Laptop Kingston FURY Impact 32GB (2x16GB) DDR5 5600MHz SODIMM", "ram", "RAM Laptop DDR5 SODIMM", "Kingston", 9, 2890000, 76),
        ("Ổ Cứng SSD Samsung 990 PRO 2TB PCIe Gen 4.0 x4 NVMe M.2 (7450MB/s)", "ram", "SSD NVMe Gen4 2TB", "Samsung", 10, 4690000, 110),
        ("Ổ Cứng SSD Samsung 990 PRO 1TB PCIe 4.0 NVMe M.2", "ram", "SSD NVMe Gen4 1TB", "Samsung", 10, 2690000, 145),
        ("Ổ Cứng SSD WD_BLACK SN850X 2TB NVMe PCIe Gen4 Kèm Heatsink", "ram", "SSD Gaming Kèm Tản Nhiệt", "WD_BLACK", 11, 4590000, 82),
        ("Ổ Cứng SSD Kingston KC3000 1024GB PCIe 4.0 x4 NVMe M.2 (7000MB/s)", "ram", "SSD NVMe KC3000 1TB", "Kingston", 9, 2390000, 130),
        ("Ổ Cứng SSD Crucial / Corsair MP700 PRO 2TB PCIe Gen 5.0 x4 (12400MB/s)", "ram", "SSD NVMe PCIe Gen5 Siêu Tốc", "Corsair", 8, 7890000, 25),
        ("Ổ Cứng SSD Di Động SanDisk Extreme Portable 2TB USB-C (Chống Sốc IP65)", "ram", "SSD Di Động Chuẩn USB-C", "WD_BLACK", 11, 4190000, 68),
        ("Ổ Cứng SSD Di Động Samsung T9 Portable 1TB USB 3.2 Gen 2x2 (2000MB/s)", "ram", "SSD Di Động Samsung T9", "Samsung", 10, 3290000, 74),
        ("Ổ Cứng HDD WD Red Plus NAS 8TB 7200RPM 256MB Cache 24/7", "ram", "Ổ Cứng HDD Chuyên Dụng Server/NAS", "WD_BLACK", 11, 5890000, 34),
        ("Thẻ Nhớ SanDisk Extreme PRO microSDXC 256GB UHS-I V30 A2", "ram", "Thẻ Nhớ Tốc Độ Cao 4K", "WD_BLACK", 11, 790000, 150),
        ("USB Kingston DataTraveler Max 512GB Type-C (Đọc 1000MB/s)", "ram", "USB Type-C Siêu Tốc", "Kingston", 9, 1290000, 95),

        # --- NHÓM 5: LAPTOP GAMING, WORKSTATION & MÀN HÌNH ĐỒ HỌA (16 SẢN PHẨM / 10 LOẠI) ---
        ("Laptop Gaming ASUS ROG Zephyrus G16 OLED (Core Ultra 9, RTX 4080, 16 inch 240Hz)", "gpu", "Laptop Gaming OLED 16 inch", "ASUS ROG", 2, 62990000, 18),
        ("Laptop Gaming Lenovo Legion Pro 7i Gen 9 (i9-14900HX, RTX 4080, 32GB, 1TB)", "gpu", "Laptop Lenovo Legion Pro", "Lenovo", 20, 58900000, 22),
        ("Laptop Lenovo ThinkPad X1 Carbon Gen 12 (Core Ultra 7, 32GB, 1TB, 14 inch 2.8K OLED)", "cpu", "Laptop Doanh Nhân Lập Trình 14 inch", "Lenovo", 20, 46900000, 30),
        ("Laptop Dell XPS 14 9440 (Intel Core Ultra 7, 32GB, RTX 4050, Màn 3.2K OLED)", "cpu", "Laptop Dell XPS Cao Cấp", "Dell", 19, 51900000, 20),
        ("Laptop Gaming Dell Alienware m16 R2 (Core Ultra 9, RTX 4070, 240Hz QHD+)", "gpu", "Laptop Dell Alienware", "Dell", 19, 49900000, 19),
        ("Laptop Gaming Acer Predator Helios Neo 16 (i7-14700HX, RTX 4060, 165Hz)", "gpu", "Laptop Acer Predator", "Acer", 21, 33990000, 42),
        ("Laptop Gaming MSI Cyborg 15 AI (Core Ultra 7, RTX 4060, 16GB, 512GB)", "gpu", "Laptop Gaming Sinh Viên", "MSI", 3, 25990000, 56),
        ("Laptop Siêu Nhẹ LG Gram 16 Pro 2026 (Core Ultra 7, Nặng 1.19kg, Pin 20h)", "cpu", "Laptop Siêu Nhẹ LG Gram", "LG", 18, 34900000, 35),
        ("Apple MacBook Pro 14 inch Chip M4 Pro (24GB Unified Memory, 512GB SSD, Space Black)", "cpu", "MacBook Pro M4 Space Black", "Apple", 22, 49990000, 38),
        ("Máy Tính Để Bàn Apple Mac Mini Chip M4 (16GB RAM, 256GB SSD, Thunderbolt 4)", "cpu", "Máy Tính Mac Mini M4", "Apple", 22, 14990000, 65),
        ("Màn Hình Gaming LG UltraGear 27GS95QE 27 inch OLED QHD 240Hz 0.03ms", "gpu", "Màn Hình Gaming OLED 240Hz", "LG", 18, 18990000, 40),
        ("Màn Hình Cong Samsung Odyssey OLED G9 49 inch DQHD 240Hz Neo Quantum", "gpu", "Màn Hình Siêu Rộng 49 inch", "Samsung", 10, 29990000, 16),
        ("Màn Hình Đồ Họa Dell UltraSharp U2724DE 27 inch QHD IPS Black 120Hz Thunderbolt 4", "mainboard", "Màn Hình Lập Trình Thunderbolt USB-C", "Dell", 19, 13690000, 58),
        ("Màn Hình Esport ASUS ROG Swift Pro PG248QP 24.1 inch 540Hz E-TN G-SYNC", "gpu", "Màn Hình Esport CS2 540Hz", "ASUS ROG", 2, 21900000, 24),
        ("Màn Hình Di Động ASUS ZenScreen 16 inch OLED USB Type-C (Màn Phụ Laptop)", "mainboard", "Màn Hình Di Động USB-C", "ASUS ROG", 2, 8490000, 46),
        ("Arm Giá Đỡ Màn Hình Đơn/Đôi Khí Nén Hợp Kim Nhôm Chuẩn VESA", "mainboard", "Giá Đỡ Arm Màn Hình", "Dell", 19, 990000, 110),

        # --- NHÓM 6: BÀN PHÍM CƠ, CHUỘT ESPORT & GAMING GEAR (14 SẢN PHẨM / 9 LOẠI) ---
        ("Chuột Không Dây Logitech G Pro X Superlight 2 DEX (8000Hz Polling Rate, 60g, Đen/Trắng)", "keyboard", "Chuột Esport 8000Hz Siêu Nhẹ", "Logitech G", 12, 3590000, 115),
        ("Chuột Không Dây Razer Viper V3 Pro HyperPolling 8000Hz (54g, Cảm Biến Focus Pro 35K)", "keyboard", "Chuột Razer Viper V3 Pro", "Razer", 13, 3890000, 88),
        ("Chuột Không Dây Razer DeathAdder V3 Pro Công Thái Học (Đen Nhám Zero-RGB, USB-C)", "keyboard", "Chuột Công Thái Học Không LED", "Razer", 13, 3290000, 92),
        ("Chuột Không Dây Công Thái Học Logitech MX Master 3S (Cuộn MagSpeed, Sạc Type-C)", "keyboard", "Chuột Lập Trình MX Master 3S", "Logitech G", 12, 2490000, 140),
        ("Bàn Phím Cơ Custom Keychron Q1 Pro QMK/VIA Wireless (Nhôm CNC Nguyên Khối, Đen/Trắng)", "keyboard", "Bàn Phím Cơ Nhôm CNC QMK", "Keychron", 14, 4490000, 64),
        ("Bàn Phím Từ Tính Akko MOD007B HE Rapid Trigger (Chuyên CS2 / Valorant, 8000Hz)", "keyboard", "Bàn Phím Rapid Trigger HE", "Keychron", 14, 3690000, 78),
        ("Bàn Phím Cơ ASUS ROG Azoth 75% Wireless Custom (Màn Hình OLED, Gasket Mount)", "keyboard", "Bàn Phím Cơ ROG Azoth", "ASUS ROG", 2, 5490000, 45),
        ("Bàn Phím Quang Học Razer Huntsman V3 Pro TKL Analog Rapid Trigger", "keyboard", "Bàn Phím Esport Huntsman V3", "Razer", 13, 5290000, 50),
        ("Bàn Phím Cơ Không Dây Low-Profile Keychron K3 Max (Siêu Mỏng Gọn Cho Laptop)", "keyboard", "Bàn Phím Cơ Low-Profile", "Keychron", 14, 2390000, 85),
        ("Bàn Di Chuột Esport SteelSeries QcK Heavy XXL / Artisan Zero XSoft", "keyboard", "Lót Chuột Esport Kiểm Soát Tâm", "SteelSeries", 15, 890000, 130),
        ("Tay Cầm Chơi Game Không Dây Xbox Series X / Flydigi Vader 4 Pro Hall Effect", "keyboard", "Tay Cầm Chơi Game PC", "SteelSeries", 15, 1690000, 72),
        ("Bộ Keycap PBT Double-Shot Tối Giản Monochrome Đen Trắng (Cherry Profile)", "keyboard", "Bộ Keycap PBT Minimalist", "Keychron", 14, 690000, 95),
        ("Bộ Điều Khiển Macro Stream Deck MK.2 (15 Phím LCD Lập Trình Tác Vụ Tự Động)", "keyboard", "Bàn Phím Macro Stream Deck", "Corsair", 8, 3790000, 40),
        ("Cáp Sạc & Truyền Dữ Liệu Coiled Custom USB Type-C Bọc Dù Cao Cấp", "keyboard", "Cáp Custom USB Type-C", "Keychron", 14, 390000, 120),

        # --- NHÓM 7: TAI NGHE, LOA, MICRO & WEBCAM (10 SẢN PHẨM / 6 LOẠI) ---
        ("Tai Nghe Chống Ồn Sony WH-1000XM5 Wireless (8 Micro AI ANC, Pin 30 Giờ, Sạc USB-C)", "headphones", "Tai Nghe Chống Ồn Flagship", "Sony", 16, 6890000, 82),
        ("Tai Nghe True Wireless Sony WF-1000XM5 Chống Ồn Chủ Động Hi-Res Audio", "headphones", "Tai Nghe In-Ear Chống Ồn", "Sony", 16, 4990000, 74),
        ("Tai Nghe Gaming Không Dây SteelSeries Arctis Nova Pro Wireless (2 Pin Thay Nóng, DAC)", "headphones", "Tai Nghe Gaming Nova Pro", "SteelSeries", 15, 7690000, 38),
        ("Tai Nghe Gaming Không Dây HyperX Cloud III Wireless (Pin 120 Giờ, DTS Spatial)", "headphones", "Tai Nghe Esport Cloud III", "SteelSeries", 15, 3190000, 96),
        ("Tai Nghe Esport Razer BlackShark V2 Pro 2026 HyperSpeed Wireless", "headphones", "Tai Nghe Razer BlackShark", "Razer", 13, 4190000, 62),
        ("Loa Bluetooth Để Bàn Marshall Acton III (Thiết Kế Cổ Điển Đen/Trắng Kem, 60W)", "headphones", "Loa Bluetooth Marshall", "Marshall", 17, 6490000, 54),
        ("Loa Bluetooth Bose SoundLink Max Portable (Chống Nước IP67, Âm Trầm Sâu)", "headphones", "Loa Di Động Bose", "Marshall", 17, 8990000, 32),
        ("Micro Thu Âm Podcast & Quay Video Elgato Wave:3 USB-C (Chống Vỡ Tiếng ClipGuard)", "headphones", "Micro Thu Âm Quay Video", "Corsair", 8, 3890000, 48),
        ("Micro Không Dây Cài Áo Quay B-Roll & Vlog Sony / DJI Mic 2 (Hộp Sạc Type-C)", "headphones", "Micro Không Dây Quay B-Roll", "Sony", 16, 5490000, 44),
        ("Webcam 4K Ultra HD Elgato Facecam Pro / Logitech Brio 4K Stream Edition", "headphones", "Webcam 4K Streaming", "Logitech G", 12, 4290000, 50),

        # --- NHÓM 8: ĐÈN GÓC SETUP, MẠNG WI-FI 7 & GIA DỤNG THÔNG MINH (8 SẢN PHẨM / 6 LOẠI) ---
        ("Đèn Treo Màn Hình Chống Chói Xiaomi / Yeelight ScreenBar Pro (Điều Khiển Núm Xoay Không Dây)", "home_living", "Đèn Treo Màn Hình ScreenBar", "Xiaomi", 24, 1190000, 145),
        ("Đèn Bàn Học & Đọc Sách Chống Cận Philips EyeCare CRI 95 (Ánh Sáng Tự Nhiên)", "home_living", "Đèn Bàn Chống Cận Đọc Sách", "Xiaomi", 24, 980000, 110),
        ("Router Gaming ASUS ROG Rapture GT-BE98 Wi-Fi 7 (4 Băng Tần 25Gbps, Cổng 10G)", "home_living", "Router Gaming Wi-Fi 7", "ASUS ROG", 2, 16900000, 22),
        ("Hệ Thống Wi-Fi Mesh 7 Toàn Nhà (3 Node, Băng Tần 6GHz Độ Trễ Thấp)", "home_living", "Hệ Thống Mạng Mesh Wi-Fi 7", "Xiaomi", 24, 5490000, 40),
        ("Máy Lọc Không Khí Khử Bụi Mịn PM2.5 Xiaomi Smart Air Purifier 4 Pro (Màn Hình OLED)", "home_living", "Máy Lọc Không Khí Phòng Làm Việc", "Xiaomi", 24, 3990000, 65),
        ("Ghế Công Thái Học Ergonomic Lưới Cao Cấp (Tựa Đầu 3D, Đỡ Lưng Tự Động)", "home_living", "Ghế Công Thái Học Lập Trình", "Xiaomi", 24, 4690000, 52),
        ("Bàn Nâng Hạ Thông Minh Smart Desk 2 Động Cơ (Nhớ 4 Vị Trí Độ Cao, Mặt Đen Nhám)", "home_living", "Bàn Nâng Hạ Điện Thông Minh", "Xiaomi", 24, 5990000, 38),
        ("Ổ Cắm Điện Đa Năng Tích Hợp Trạm Sạc Nhanh GaN 100W 4 Cổng USB Type-C", "home_living", "Ổ Cắm Trạm Sạc GaN Type-C", "Tomtoc", 25, 1290000, 95),

        # --- NHÓM 9: ĐỒNG HỒ THỂ THAO, CHẠY BỘ & THIẾT BỊ SỨC KHỎE (6 SẢN PHẨM / 4 LOẠI) ---
        ("Đồng Hồ Chạy Bộ & Thể Thao Garmin Forerunner 265 AMOLED (Đo VO2 Max, Pace, Nhịp Tim)", "health_care", "Đồng Hồ Chạy Bộ Garmin GPS", "Garmin", 23, 10490000, 62),
        ("Đồng Hồ Đa Môn Phối Hợp Garmin Fenix 8 Sapphire Solar Titanium", "health_care", "Đồng Hồ Garmin Fenix Flagship", "Garmin", 23, 24990000, 25),
        ("Máy Massage Cổ Vai Gáy Xung Điện Hồng Ngoại Chườm Ấm (Cho Văn Phòng & Người Lớn Tuổi)", "health_care", "Máy Massage Cổ Vai Gáy", "Garmin", 23, 680000, 140),
        ("Súng Massage Cầm Tay Giảm Căng Cơ Sau Tập Luyện & Chạy Bộ (6 Đầu Chuyên Dụng, Sạc Type-C)", "health_care", "Súng Massage Cơ Thể Thao", "Garmin", 23, 1290000, 85),
        ("Cân Điện Tử Thông Minh Phân Tích 13 Chỉ Số Cơ Thể, Tỷ Lệ Mỡ & Cơ Bắp", "health_care", "Cân Thông Minh Đo Chỉ Số Cơ Thể", "Garmin", 23, 790000, 110),
        ("Máy Đo Huyết Áp Bắp Tay Điện Tử Tự Động Omron Hem-7156T Bluetooth", "health_care", "Máy Đo Huyết Áp Omron", "Garmin", 23, 1650000, 70),

        # --- NHÓM 10: BALO LAPTOP, TRẠM SẠC GAN USB-C & PHỤ KIỆN DI ĐỘNG (6 SẢN PHẨM / 4 LOẠI) ---
        ("Balo Laptop Chống Sốc Tomtoc TechPack 16 inch (Vải Cordura Chống Nước, Đen Minimalist)", "fashion", "Balo Laptop Chống Sốc 16 inch", "Tomtoc", 25, 1890000, 95),
        ("Túi Chống Sốc Laptop 14 inch / 16 inch Tomtoc CornerArmor 360 Độ", "fashion", "Túi Chống Sốc Laptop 360", "Tomtoc", 25, 790000, 150),
        ("Balo Nhiếp Ảnh & Quay Phim Peak Design Everyday Backpack 20L (Đựng Gimbal, Máy Ảnh & Laptop)", "fashion", "Balo Quay Phim & Công Nghệ", "Tomtoc", 25, 5890000, 32),
        ("Pin Dự Phòng Sạc Nhanh Laptop Anker Prime 27.650mAh 250W (3 Cổng USB-C PD 3.1, Màn Hình Số)", "fashion", "Pin Dự Phòng Laptop 250W USB-C", "Tomtoc", 25, 3490000, 68),
        ("Củ Sạc Nhanh Ugreen Nexode GaN 140W 3 Cổng USB Type-C PD 3.1 (Gọn Nhẹ Cho Workstation)", "fashion", "Củ Sạc Nhanh GaN 140W Type-C", "Tomtoc", 25, 1490000, 120),
        ("Docking Station Thunderbolt 4 / USB-C 12-in-1 (Xuất 2 Màn 4K60Hz, LAN 2.5GbE, PD 100W)", "fashion", "Hub Docking Station USB-C", "Tomtoc", 25, 2690000, 84)
    ]

    products_out = []
    for idx, item in enumerate(raw_specs, start=1):
        name, cat, p_type, brand, seller_id, price, sold = item
        q_cat = urllib.parse.quote(cat)
        q_type = urllib.parse.quote(p_type)
        q_brand = urllib.parse.quote(brand)
        icon_svg_url = f"/api/settings/product-icon-svg?category={q_cat}&type={q_type}&brand={q_brand}&id={idx}"
        products_out.append({
            "id": idx,
            "name": name,
            "category": cat,
            "product_type": p_type,
            "brand": brand,
            "seller_id": seller_id,
            "price": price,
            "original_price": int(round(price * 1.15, -4)),
            "stock": 35 + (idx % 60),
            "sold_count": sold,
            "rating": 4.9 if idx % 2 == 0 else 5.0,
            "warranty_months": 36 if cat in ("gpu", "cpu", "mainboard", "ram") else 24,
            "image_url": icon_svg_url,
            "has_custom_photo": 0,
            "description": f"{name} — Phân phối chính hãng bởi đối tác {brand} (Phân loại: {p_type}). Bảo hành điện tử qua mã QR và bảo vệ 100% bởi Quỹ Bảo Lãnh Thanh Toán Escrow."
        })
    return products_out


def _build_6_campaigns_events_catalog():
    return _build_9_campaigns_events_catalog()


def _build_9_campaigns_events_catalog():
    return [
        {
            "event_code": "TECH_PC_EXPO_2026",
            "event_name": "Siêu Hội Build PC, Card Đồ Họa RTX & Workstation AI 2026",
            "date_label": "Tháng 11",
            "theme_color": "rgb(118, 185, 0)",
            "description": "Trợ giá trực tiếp GPU GeForce RTX 40-Series, CPU Core Ultra / Ryzen X3D, Màn hình OLED 240Hz và Linh kiện chính hãng trên Nexora Mall.",
            "voucher_code": "NEXORAMALL100K",
            "discount_percent": 18,
            "is_active": 1
        },
        {
            "event_code": "EVENT_20_11",
            "event_name": "Tri Ân Thầy Cô 20/11 — Trợ Giá Laptop, Màn Hình & Thiết Bị Học Tập",
            "date_label": "20/11",
            "theme_color": "rgb(14, 165, 233)",
            "description": "Ưu đãi đặc biệt cho Sinh viên & Giảng viên khi nâng cấp Laptop lập trình, Đèn học chống cận, Balo chống sốc và Phụ kiện USB-C trên Nexora Mall.",
            "voucher_code": "TRIAN2011",
            "discount_percent": 15,
            "is_active": 1
        },
        {
            "event_code": "ESPORT_GEAR_WEEK",
            "event_name": "Tuần Lễ Gaming Gear Esport CS2 — Chuột 8000Hz & Phím Rapid Trigger",
            "date_label": "Esport Week",
            "theme_color": "rgb(245, 158, 11)",
            "description": "Giảm sâu Chuột không dây siêu nhẹ 8000Hz Polling Rate, Bàn phím từ tính HE Rapid Trigger và Tai nghe Esport không độ trễ trên Nexora Mall.",
            "voucher_code": "GEAR50K",
            "discount_percent": 20,
            "is_active": 0
        },
        {
            "event_code": "BLACK_FRIDAY_CYBER",
            "event_name": "Black Friday & Cyber Monday — Săn Deal Công Nghệ Giảm Tới 35%",
            "date_label": "29/11",
            "theme_color": "rgb(168, 85, 247)",
            "description": "Đại tiệc săn sale lớn nhất năm cho toàn bộ các Gian hàng Flagship Mall trên Nexora Mall.",
            "voucher_code": "BLACKFRIDAY250K",
            "discount_percent": 30,
            "is_active": 0
        },
        {
            "event_code": "SMART_LIVING_HEALTH",
            "event_name": "Ngày Hội Sức Khỏe Thể Thao & Góc Setup Minimalist Không Dây",
            "date_label": "Lifestyle",
            "theme_color": "rgb(16, 185, 129)",
            "description": "Đồng hồ chạy bộ Garmin GPS, Máy massage cổ vai gáy, Ghế công thái học và Trạm sạc GaN Type-C gọn gàng trên Nexora Mall.",
            "voucher_code": "HOATOC50K",
            "discount_percent": 15,
            "is_active": 0
        },
        {
            "event_code": "YEAR_END_FESTIVAL",
            "event_name": "Lễ Hội Cuối Năm & Đón Năm Mới — Nâng Cấp Dàn Máy Toàn Diện",
            "date_label": "12/12",
            "theme_color": "rgb(239, 68, 68)",
            "description": "Tặng kèm gói bảo hành VIP 36 tháng và nhân đôi Xu thưởng Nông trại Voucher trên Nexora Mall.",
            "voucher_code": "SIEUSALE1111",
            "discount_percent": 22,
            "is_active": 0
        },
        {
            "event_code": "AI_WORKSTATION_SUMMIT_2026",
            "event_name": "Đại Hội Siêu Máy Trạm AI, GPU VRAM Lớn & Deep Learning 2026",
            "date_label": "AI Summit",
            "theme_color": "rgb(5, 150, 105)",
            "description": "Hội tụ siêu máy trạm AI, máy chủ GPU đa luồng, VRAM khủng và giải pháp tính toán hiệu năng cao cho doanh nghiệp trên Nexora Mall.",
            "voucher_code": "NEXORAAI200K",
            "discount_percent": 20,
            "is_active": 1
        },
        {
            "event_code": "NEXTGEN_UPGRADE_TRADEIN",
            "event_name": "Tuần Lễ Thu Cũ Đổi Mới & Nâng Cấp Linh Kiện Trợ Giá Bảo Lãnh Escrow",
            "date_label": "Trade-In",
            "theme_color": "rgb(236, 72, 153)",
            "description": "Trợ giá thu cũ đổi mới lên đời GPU, CPU, Laptop thế hệ mới với tiền trợ giá bảo lãnh Escrow 100% an toàn trên Nexora Mall.",
            "voucher_code": "UPGRADE250K",
            "discount_percent": 25,
            "is_active": 0
        },
        {
            "event_code": "BACK_TO_CAMPUS_DEV",
            "event_name": "Ngày Hội Sinh Viên Công Nghệ & Lập Trình Viên — Trợ Giá Laptop & Phím Cơ",
            "date_label": "Campus Dev",
            "theme_color": "rgb(59, 130, 246)",
            "description": "Đặc quyền sinh viên công nghệ thông tin và developer: trợ giá laptop lập trình, bàn phím cơ và màn hình mở rộng trên Nexora Mall.",
            "voucher_code": "SINHVIEN150K",
            "discount_percent": 18,
            "is_active": 0
        }
    ]


def ensure_upgraded_json_files_on_disk():
    os.makedirs(DATA_JSON_DIR, exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, "database"), exist_ok=True)
    stores_path = os.path.join(DATA_JSON_DIR, "1_danh_sach_gian_hang.json")
    prods_path = os.path.join(DATA_JSON_DIR, "2_danh_sach_san_pham.json")
    events_path = os.path.join(DATA_JSON_DIR, "3_danh_sach_su_kien.json")

    # Nếu các file JSON đã tồn tại và có dữ liệu quy mô lớn, giữ nguyên không ghi đè
    stores_exist = os.path.isfile(stores_path) and os.path.getsize(stores_path) > 1000
    prods_exist = os.path.isfile(prods_path) and os.path.getsize(prods_path) > 10000
    events_exist = os.path.isfile(events_path) and os.path.getsize(events_path) > 500

    if stores_exist and prods_exist and events_exist:
        return

    stores_data = _build_24_official_stores_catalog()
    prods_data = _build_120_diverse_products_catalog()
    events_data = _build_9_campaigns_events_catalog()

    try:
        if not stores_exist:
            with open(stores_path, "w", encoding="utf-8") as f:
                json.dump(stores_data, f, ensure_ascii=False, indent=2)
        if not prods_exist:
            with open(prods_path, "w", encoding="utf-8") as f:
                json.dump(prods_data, f, ensure_ascii=False, indent=2)
        if not events_exist:
            with open(events_path, "w", encoding="utf-8") as f:
                json.dump(events_data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def apply_json_catalog_to_sqlite(seed_stores=True, seed_products=True, seed_events=True, clear_existing_products=False):
    ensure_upgraded_json_files_on_disk()
    conn = _get_direct_sqlite_conn()
    cur = conn.cursor()

    # Đảm bảo đầy đủ toàn bộ các cột cần thiết trên cả bảng products và bảng users
    for col_sql in (
        "ALTER TABLE products ADD COLUMN product_type TEXT DEFAULT ''",
        "ALTER TABLE products ADD COLUMN brand TEXT DEFAULT ''",
        "ALTER TABLE products ADD COLUMN original_price REAL DEFAULT 0",
        "ALTER TABLE products ADD COLUMN warranty_months INTEGER DEFAULT 36",
        "ALTER TABLE products ADD COLUMN has_custom_photo INTEGER DEFAULT 0",
        "ALTER TABLE users ADD COLUMN company_name TEXT DEFAULT ''",
        "ALTER TABLE users ADD COLUMN store_name TEXT DEFAULT ''",
        "ALTER TABLE users ADD COLUMN shop_tier TEXT DEFAULT 'mall'",
        "ALTER TABLE users ADD COLUMN verified_tick INTEGER DEFAULT 1",
        "ALTER TABLE users ADD COLUMN brand TEXT DEFAULT ''"
    ):
        try:
            cur.execute(col_sql)
        except Exception:
            pass

    stores_count = 0
    prods_count = 0
    events_count = 0

    if seed_stores:
        stores_list = _build_24_official_stores_catalog()
        try:
            with open(os.path.join(DATA_JSON_DIR, "1_danh_sach_gian_hang.json"), "r", encoding="utf-8") as sf:
                loaded_s = json.load(sf)
                if isinstance(loaded_s, list) and loaded_s:
                    stores_list = loaded_s
        except Exception:
            pass

        for sh in stores_list:
            uname = str(sh.get("username") or "").strip()
            st_name = str(sh.get("store_name") or "").strip()
            if not uname or not st_name:
                continue
            sh_email = str(sh.get("email") or f"{uname}@nexora.vn").strip()
            sh_phone = str(sh.get("phone") or "18006588").strip()
            sh_comp = str(sh.get("company_name") or st_name).strip()
            sh_tier = str(sh.get("shop_tier") or "mall").strip()
            sh_tick = int(sh.get("verified_tick") if sh.get("verified_tick") is not None else 1)
            sh_brand = str(sh.get("brand") or "").strip()

            try:
                cur.execute(
                    "SELECT id, role FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(COALESCE(store_name, '')) = LOWER(?) LIMIT 1",
                    (uname, st_name)
                )
                row = cur.fetchone()
                if row:
                    keep_role = "admin" if str(row["role"] or "").lower() == "admin" else "seller"
                    cur.execute(
                        """
                        UPDATE users
                        SET store_name = ?, company_name = ?, phone = ?, role = ?,
                            shop_tier = ?, verified_tick = ?, brand = ?
                        WHERE id = ?
                        """,
                        (st_name, sh_comp, sh_phone, keep_role, sh_tier, sh_tick, sh_brand, int(row["id"]))
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO users (username, password, full_name, email, phone, role, company_name, store_name, shop_tier, verified_tick, brand, coins)
                        VALUES (?, '123456', ?, ?, ?, 'seller', ?, ?, ?, ?, ?, 100000)
                        """,
                        (uname, st_name, sh_email, sh_phone, sh_comp, st_name, sh_tier, sh_tick, sh_brand)
                    )
                stores_count += 1
            except Exception:
                pass

    if seed_products:
        if clear_existing_products:
            cur.execute("DELETE FROM products")
        prods_list = _build_120_diverse_products_catalog()
        try:
            with open(os.path.join(DATA_JSON_DIR, "2_danh_sach_san_pham.json"), "r", encoding="utf-8") as pf:
                loaded_p = json.load(pf)
                if isinstance(loaded_p, list) and loaded_p:
                    prods_list = loaded_p
        except Exception:
            pass

        for p in prods_list:
            pid = int(p.get("id") or 0)
            pname = str(p.get("name") or "").strip()
            if not pname:
                continue
            pcat = str(p.get("category") or "gpu").strip()
            ptype = str(p.get("product_type") or pcat.upper()).strip()
            pbrand = str(p.get("brand") or "NVIDIA").strip()
            pimg = str(p.get("image_url") or p.get("image") or "").strip()
            if not pimg or "icon.png" in pimg:
                pimg = f"/api/settings/product-icon-svg?category={urllib.parse.quote(pcat)}&type={urllib.parse.quote(ptype)}&brand={urllib.parse.quote(pbrand)}&id={pid}"

            try:
                cur.execute("SELECT id FROM products WHERE id = ? OR LOWER(name) = LOWER(?)", (pid, pname))
                ex = cur.fetchone()
                if ex:
                    cur.execute(
                        """
                        UPDATE products
                        SET name = ?, category = ?, product_type = ?, brand = ?, seller_id = ?,
                            price = ?, original_price = ?, stock = ?, sold_count = ?, rating = ?,
                            warranty_months = ?, image_url = ?, description = ?
                        WHERE id = ?
                        """,
                        (
                            pname, pcat, ptype, pbrand, int(p.get("seller_id") or 2),
                            float(p.get("price") or 1590000),
                            float(p.get("original_price") or float(p.get("price") or 1590000) * 1.15),
                            int(p.get("stock") or 40),
                            int(p.get("sold_count") or 25),
                            float(p.get("rating") or 4.9),
                            int(p.get("warranty_months") or 36),
                            pimg,
                            p.get("description") or pname,
                            int(ex["id"])
                        )
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO products (
                            id, name, category, product_type, brand, seller_id, price, original_price,
                            stock, sold_count, rating, warranty_months, image_url, description
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            pid if pid > 0 else None,
                            pname, pcat, ptype, pbrand, int(p.get("seller_id") or 2),
                            float(p.get("price") or 1590000),
                            float(p.get("original_price") or float(p.get("price") or 1590000) * 1.15),
                            int(p.get("stock") or 40),
                            int(p.get("sold_count") or 25),
                            float(p.get("rating") or 4.9),
                            int(p.get("warranty_months") or 36),
                            pimg,
                            p.get("description") or pname
                        )
                    )
                prods_count += 1
            except Exception:
                pass

    if seed_events:
        events_list = _build_6_campaigns_events_catalog()
        try:
            with open(os.path.join(DATA_JSON_DIR, "3_danh_sach_su_kien.json"), "r", encoding="utf-8") as ef:
                loaded_e = json.load(ef)
                if isinstance(loaded_e, list):
                    events_list = loaded_e
        except Exception:
            pass

        try:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_code TEXT UNIQUE,
                    event_name TEXT,
                    date_label TEXT,
                    theme_color TEXT,
                    description TEXT,
                    voucher_code TEXT,
                    discount_percent INTEGER DEFAULT 15,
                    is_active INTEGER DEFAULT 0
                )
                """
            )
            for ev in events_list:
                ecode = str(ev.get("event_code") or "").strip()
                ename = str(ev.get("event_name") or ev.get("title") or "").strip()
                if not ecode or not ename:
                    continue
                cur.execute("SELECT id FROM events WHERE UPPER(event_code) = UPPER(?)", (ecode,))
                erow = cur.fetchone()
                if erow:
                    cur.execute(
                        """
                        UPDATE events
                        SET event_name = ?, date_label = ?, theme_color = ?, description = ?,
                            voucher_code = ?, discount_percent = ?, is_active = ?
                        WHERE id = ?
                        """,
                        (
                            ename,
                            ev.get("date_label") or "Sự Kiện",
                            ev.get("theme_color") or "rgb(118, 185, 0)",
                            ev.get("description") or "",
                            ev.get("voucher_code") or "NVIDIAMALL100K",
                            int(ev.get("discount_percent") or 15),
                            int(ev.get("is_active") if ev.get("is_active") is not None else 0),
                            int(erow["id"])
                        )
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO events (event_code, event_name, date_label, theme_color, description, voucher_code, discount_percent, is_active)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            ecode, ename,
                            ev.get("date_label") or "Sự Kiện",
                            ev.get("theme_color") or "rgb(118, 185, 0)",
                            ev.get("description") or "",
                            ev.get("voucher_code") or "NVIDIAMALL100K",
                            int(ev.get("discount_percent") or 15),
                            int(ev.get("is_active") if ev.get("is_active") is not None else 0)
                        )
                    )
                events_count += 1
        except Exception:
            pass

    conn.commit()
    conn.close()
    return {"stores": stores_count, "products": prods_count, "events": events_count}


def sync_events_and_vouchers_from_data_json(conn=None):
    st = _load_admin_control_state()
    if st.get("manual_wipe_mode"):
        return True
    return True


builtins.sync_events_and_vouchers_from_data_json = sync_events_and_vouchers_from_data_json


def _auto_boot_seed_v80_catalog_once():
    ensure_upgraded_json_files_on_disk()
    st = _load_admin_control_state()
    if not st.get("initial_v80_seeded") and not st.get("manual_wipe_mode"):
        try:
            apply_json_catalog_to_sqlite(seed_stores=True, seed_products=True, seed_events=True, clear_existing_products=True)
            st["initial_v80_seeded"] = True
            _save_admin_control_state(st)
        except Exception:
            pass
