import sys
import os
import re
import ast
import json
import zlib
import hmac
import shutil
import base64
import hashlib
import secrets
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QPlainTextEdit, QFileDialog, QMessageBox
)

SHIELD_SIGNATURE = "NIVIDA-CAT-SHIELD-OBFUSCATED-V25"

# Dấu hiệu nhận diện Tệp 1 (Frontend JS của Mèo) khi quét toàn bộ mã nguồn
JS_CAT_SIGNATURES = (
    "WebLiquidCatAssistant",
    "CohesiveSoftBody",
    "cycleCatBreed",
    "renderCatCanvas",
    "runSearchAndCartChoreography"
)

# Dấu hiệu nhận diện Tệp 2 (Backend Python của Mèo) khi quét toàn bộ mã nguồn
PY_CAT_SIGNATURES = (
    "find_matching_products_for_cat",
    "call_groq_for_cat_assistant",
    "strip_accents_cat"
)

JS_INTERNAL_IDENTIFIERS_TO_MANGLE = [
    "CohesiveSoftBody",
    "WebLiquidCatAssistant",
    "DEFAULT_BREED",
    "CAT_BREEDS",
    "BREED_KEYS",
    "lerpVal",
    "sleepMs",
    "setLiquidState",
    "triggerSquish",
    "stepShape",
    "getLocalContourPoints",
    "loadSavedCatState",
    "saveCatState",
    "initCrossTabSync",
    "injectStylesAndDOM",
    "resizeCanvas",
    "cycleCatBreed",
    "pickRandomScreenPerchPoint",
    "goToCeilingWalk",
    "goToRandom2DTarget",
    "moveToPointAsync",
    "findProductCardRectOnScreen",
    "runSearchAndCartChoreography",
    "bindEvents",
    "toggleDock",
    "onCatClicked",
    "setCatState",
    "showBubble",
    "spawnParticle",
    "sendCommandToCat",
    "executeCommandResponse",
    "updateCatBehavior",
    "renderCatCanvas",
    "softBody",
    "numNodes",
    "baseRx",
    "baseRy",
    "targetScaleX",
    "targetScaleY",
    "smoothScaleX",
    "smoothScaleY",
    "breathPhase",
    "choreographyBusy",
    "moveSpeedOverride",
    "carryingLabel",
    "blinkTimer",
    "eyeOpen",
    "bodyTilt"
]

PY_INTERNAL_IDENTIFIERS_TO_MANGLE = [
    "strip_accents_cat",
    "find_matching_products_for_cat",
    "call_groq_for_cat_assistant",
    "stop_words",
    "cat_synonyms",
    "hunt_triggers"
]

DEFAULT_CAT_ENGINE_PY_TEMPLATE = '''"""
AI_ENGINE/CAT_ASSISTANT_ENGINE.PY - ĐỘNG CƠ XỬ LÝ NGÔN NGỮ & SĂN ĐỒ CỦA MÈO LỎNG AI
"""
import re
import json
import unicodedata

stop_words = {"tim", "mua", "cho", "toi", "con", "meo", "oi", "shop", "san", "pham", "gia", "re"}
cat_synonyms = {
    "vga": "gpu",
    "card": "gpu",
    "man hinh": "oled",
    "chip": "cpu",
    "phim": "keyboard",
    "chuot": "mouse",
    "tai nghe": "headphones"
}
hunt_triggers = ("san", "tim", "tha", "mang", "mua", "chon", "goi y")


def strip_accents_cat(text):
    if not text:
        return ""
    norm = unicodedata.normalize("NFD", str(text))
    clean = "".join(ch for ch in norm if unicodedata.category(ch) != "Mn")
    return clean.replace("đ", "d").replace("Đ", "D").lower().strip()


def find_matching_products_for_cat(query_text, products_list, limit=4):
    q_norm = strip_accents_cat(query_text)
    for k, v in cat_synonyms.items():
        if k in q_norm:
            q_norm += " " + v
    tokens = [t for t in re.split(r"\\W+", q_norm) if len(t) > 1 and t not in stop_words]
    scored = []
    for prod in (products_list or []):
        hay = strip_accents_cat(f"{prod.get('name', '')} {prod.get('category', '')} {prod.get('brand', '')} {prod.get('product_type', '')}")
        score = sum(3 for tk in tokens if tk in hay)
        if score > 0:
            scored.append((score, prod))
    scored.sort(key=lambda x: (-x[0], float(x[1].get("price") or 0)))
    return [item[1] for item in scored[:limit]]


def call_groq_for_cat_assistant(user_message, matched_products=None):
    has_hunt = any(trig in strip_accents_cat(user_message) for trig in hunt_triggers)
    if matched_products:
        top_names = ", ".join(str(p.get("name") or "")[:36] for p in matched_products[:3])
        return {
            "reply": f"Meow~ Mèo đã đánh hơi và tha về cho bạn {len(matched_products)} món siêu hời: {top_names}!",
            "hunt_mode": has_hunt,
            "products": matched_products
        }
    return {
        "reply": "Meow~ Bạn cứ gõ tên linh kiện PC, Laptop hoặc Voucher, Mèo Lỏng sẽ chạy đi tha về giỏ cho bạn ngay!",
        "hunt_mode": False,
        "products": []
    }
'''


class TwoWayCatObfuscatorV25:
    def auto_detect_project_root(self, initial_dir=None):
        """
        Tự động dò tìm thư mục gốc thực sự của dự án (nơi chứa app.py hoặc thư mục core/)
        kể cả khi người dùng chạy script từ thư mục cha hoặc thư mục con.
        """
        candidates = []
        if initial_dir:
            candidates.append(os.path.abspath(initial_dir))
        script_dir = os.path.dirname(os.path.abspath(__file__))
        candidates.extend([
            script_dir,
            os.getcwd(),
            os.path.dirname(script_dir),
            os.path.dirname(os.getcwd())
        ])

        for base in candidates:
            if not os.path.isdir(base):
                continue
            if os.path.isfile(os.path.join(base, "app.py")) and os.path.isdir(os.path.join(base, "core")):
                return base
            # Kiểm tra các thư mục con cấp 1 (VD: đang đứng ở Downloads -> tự tìm vào Downloads/Nvdia)
            try:
                for sub in os.listdir(base):
                    sub_full = os.path.join(base, sub)
                    if os.path.isdir(sub_full) and os.path.isfile(os.path.join(sub_full, "app.py")) and os.path.isdir(os.path.join(sub_full, "core")):
                        return sub_full
            except Exception:
                pass

        return os.path.abspath(initial_dir or ".")

    def resolve_active_cat_files(self, project_root, auto_create_missing_py=True):
        """
        Quét toàn bộ cây thư mục mã nguồn (Full Source Tree Scan) để tìm chính xác 2 tệp làm nên con Mèo:
        1. Tệp Frontend JS (Giao diện & Vật lý Mèo: core/cat_widget.js)
        2. Tệp Backend PY (Động cơ AI của Mèo: ai_engine/cat_assistant_engine.py)
        """
        project_root = self.auto_detect_project_root(project_root)
        self_abs = os.path.abspath(__file__)

        skip_dirs = {
            "venv", ".venv", "env", ".git", "node_modules", "__pycache__",
            "backups", "recycled_cat_core", "logs", "database", "assets"
        }

        js_candidates = []
        py_candidates = []

        for curr_root, dirs, files in os.walk(project_root):
            dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(".")]

            for fname in files:
                if fname.endswith((".bak", ".tmp", ".enc")):
                    continue
                full_p = os.path.join(curr_root, fname)
                if os.path.abspath(full_p) == self_abs:
                    continue

                rel_p = os.path.relpath(full_p, project_root).replace("\\", "/")
                low_name = fname.lower()

                # --- XÉT TỆP 1: FRONTEND JS CỦA MÈO ---
                if low_name.endswith(".js"):
                    score_js = 0
                    if low_name == "cat_widget.js":
                        score_js += 100
                    elif "cat" in low_name and "widget" in low_name:
                        score_js += 60

                    try:
                        with open(full_p, "r", encoding="utf-8", errors="ignore") as rf:
                            content = rf.read(25000)
                        for sig in JS_CAT_SIGNATURES:
                            if sig in content:
                                score_js += 30
                        if "NIVIDA-CAT-SHIELD-OBFUSCATED" in content and "cat" in low_name:
                            score_js += 80
                    except Exception:
                        pass

                    if score_js >= 50:
                        js_candidates.append((score_js, rel_p))

                # --- XÉT TỆP 2: BACKEND PYTHON CỦA MÈO ---
                elif low_name.endswith(".py"):
                    # Không mã hóa nhầm tệp chạy chính app.py hoặc server.py
                    if low_name in ("app.py", "server.py", "smart_patcher.py", "cat_code_obfuscator.py"):
                        continue

                    score_py = 0
                    if low_name == "cat_assistant_engine.py":
                        score_py += 100
                    elif "cat" in low_name and ("engine" in low_name or "assistant" in low_name):
                        score_py += 70

                    try:
                        with open(full_p, "r", encoding="utf-8", errors="ignore") as rf:
                            content = rf.read(25000)
                        for sig in PY_CAT_SIGNATURES:
                            if sig in content:
                                score_py += 35
                        if "NIVIDA-CAT-SHIELD-OBFUSCATED" in content and "cat" in low_name:
                            score_py += 80
                    except Exception:
                        pass

                    if score_py >= 50:
                        py_candidates.append((score_py, rel_p))

        js_candidates.sort(key=lambda x: (-x[0], len(x[1])))
        py_candidates.sort(key=lambda x: (-x[0], len(x[1])))

        # Nếu chưa tìm thấy tệp Python của Mèo trên ổ đĩa, kiểm tra trong Vault hoặc tự động khởi tạo ai_engine/cat_assistant_engine.py
        if not py_candidates and auto_create_missing_py:
            default_py_rel = "ai_engine/cat_assistant_engine.py"
            default_py_full = os.path.join(project_root, "ai_engine", "cat_assistant_engine.py")
            os.makedirs(os.path.dirname(default_py_full), exist_ok=True)
            with open(default_py_full, "w", encoding="utf-8", newline="\n") as wf:
                wf.write(DEFAULT_CAT_ENGINE_PY_TEMPLATE)
            py_candidates.append((100, default_py_rel))

        found_two_files = []
        if js_candidates:
            found_two_files.append(js_candidates[0][1])
        if py_candidates:
            found_two_files.append(py_candidates[0][1])

        return found_two_files

    def derive_keys(self, passphrase, salt_bytes):
        master = hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"), salt_bytes, 200000, dklen=64)
        return master[:32], master[32:]

    def stream_cipher_crypt(self, data_bytes, enc_key, iv_bytes):
        out = bytearray(len(data_bytes))
        block_count = (len(data_bytes) + 31) // 32
        for blk_idx in range(block_count):
            counter_bytes = blk_idx.to_bytes(4, "big")
            keystream_blk = hashlib.sha256(enc_key + iv_bytes + counter_bytes).digest()
            start = blk_idx * 32
            end = min(len(data_bytes), start + 32)
            for j in range(start, end):
                out[j] = data_bytes[j] ^ keystream_blk[j - start]
        return bytes(out)

    def mangle_js_source(self, js_code):
        mangled = re.sub(r"^\s*//.*$", "", js_code, flags=re.MULTILINE)
        used_hex = set()
        for ident in sorted(JS_INTERNAL_IDENTIFIERS_TO_MANGLE, key=len, reverse=True):
            while True:
                candidate = "_0x" + secrets.token_hex(3)
                if candidate not in used_hex:
                    used_hex.add(candidate)
                    break
            mangled = re.sub(rf"\b{re.escape(ident)}\b", candidate, mangled)

        lines = [ln.strip() for ln in mangled.splitlines() if ln.strip()]
        return "\n".join(lines)

    def mangle_py_source(self, py_code):
        mangled = py_code
        used_hex = set()
        for ident in sorted(PY_INTERNAL_IDENTIFIERS_TO_MANGLE, key=len, reverse=True):
            while True:
                candidate = "_nvx_" + secrets.token_hex(3)
                if candidate not in used_hex:
                    used_hex.add(candidate)
                    break
            mangled = re.sub(rf"\b{re.escape(ident)}\b", candidate, mangled)
        ast.parse(mangled)
        return mangled

    def build_js_polymorphic_wrapper(self, original_js):
        """
        Sử dụng `var` trong IIFE để tương thích 100% với bộ lọc JS của app.py
        và không bao giờ gây lỗi trùng biến `_0x...` trên trình duyệt.
        """
        mangled_js = self.mangle_js_source(original_js)
        utf8_bytes = mangled_js.encode("utf-8")

        k1 = secrets.randbelow(180) + 33
        k2 = secrets.randbelow(180) + 21
        k3 = secrets.randbelow(45) + 7

        scrambled = [((b ^ ((i * k3 + k1) & 0xFF)) + k2) for i, b in enumerate(utf8_bytes)]
        chunk_size = 48
        chunks = [scrambled[i:i + chunk_size] for i in range(0, len(scrambled), chunk_size)]
        if not chunks:
            chunks = [[]]

        perm = list(range(len(chunks)))
        secrets.SystemRandom().shuffle(perm)
        shuffled_chunks = [None] * len(chunks)
        for orig_idx, shuf_idx in enumerate(perm):
            shuffled_chunks[shuf_idx] = chunks[orig_idx]

        var_names = ["_0x" + secrets.token_hex(3) for _ in range(len(chunks))]
        fn_decoy = "_0x" + secrets.token_hex(3)
        arr_map_name = "_0x" + secrets.token_hex(3)

        lines = [
            "/* " + SHIELD_SIGNATURE + ": MULTI-LAYER AST MANGLED & POLYMORPHIC STREAM */",
            "(function(_w,_d){",
            "var " + fn_decoy + "=function(_a,_b){return Math.sin(_a)*Math.cos(_b)+0x5f3759df;};"
        ]
        for vname, ch_list in zip(var_names, shuffled_chunks):
            lines.append("var " + vname + "=[" + ",".join(str(x) for x in ch_list) + "];")

        lines.append("var " + arr_map_name + "=[" + ",".join(var_names) + "];")
        lines.append("var _ord=[" + ",".join(str(x) for x in perm) + "];")
        lines.append("var _flat=[];")
        lines.append("for(var _i=0;_i<_ord.length;_i++){var _ck=" + arr_map_name + "[_ord[_i]];for(var _m=0;_m<_ck.length;_m++){_flat.push(_ck[_m]);}}")
        lines.append("var _buf=new Uint8Array(_flat.length);")
        lines.append(
            "for(var _j=0;_j<_flat.length;_j++){_buf[_j]=((_flat[_j]-"
            + str(k2) + ")^((_j*" + str(k3) + "+" + str(k1) + ")&255))&255;}"
        )
        lines.append("var _exec=new TextDecoder('utf-8').decode(_buf);")
        lines.append("(0,eval)(_exec);")
        lines.append("})(window,document);")
        return "\n".join(lines) + "\n"

    def build_py_polymorphic_wrapper(self, original_py):
        mangled_py = self.mangle_py_source(original_py)
        compressed = zlib.compress(mangled_py.encode("utf-8"), level=9)

        k1 = secrets.randbelow(190) + 31
        k2 = secrets.randbelow(53) + 11
        scrambled = bytes((b ^ ((idx * k2 + k1) & 0xFF)) for idx, b in enumerate(compressed))
        b85_payload = base64.b85encode(scrambled).decode("ascii")

        chunks = [b85_payload[i:i + 76] for i in range(0, len(b85_payload), 76)]
        tuple_lines = ",\n    ".join(repr(c) for c in chunks)

        py_stub = (
            "# " + SHIELD_SIGNATURE + ": ENCRYPTED PYTHON MODULE\n"
            "import zlib as _z, base64 as _b\n\n"
            "_AI_GUARD_NOTICE = 'ENCRYPTED_TENSOR_STREAM_DO_NOT_MODIFY'\n"
            "_STREAM_BLOCKS = (\n    " + tuple_lines + "\n)\n"
            "_ENC_BYTES = _b.b85decode(''.join(_STREAM_BLOCKS))\n"
            "_DEC_BYTES = bytes((_v ^ ((_i * " + str(k2) + " + " + str(k1) + ") & 0xFF)) for _i, _v in enumerate(_ENC_BYTES))\n"
            "exec(compile(_z.decompress(_DEC_BYTES).decode('utf-8'), '<nivida_cat_shield>', 'exec'), globals())\n"
        )
        ast.parse(py_stub)
        return py_stub

    def verify_py_wrapper_self_test(self, py_stub_code):
        ast.parse(py_stub_code)
        m_k = re.search(r"\(_i \* (\d+) \+ (\d+)\) & 0xFF", py_stub_code)
        if not m_k:
            raise RuntimeError("Không tìm thấy khóa giải mã trong bài kiểm tra Self-Test Python!")
        k2_val = int(m_k.group(1))
        k1_val = int(m_k.group(2))
        literals = re.findall(r"^\s*'([^']+)'", py_stub_code, re.MULTILINE)
        enc_bytes = base64.b85decode("".join(literals))
        dec_bytes = bytes((v ^ ((i * k2_val + k1_val) & 0xFF)) for i, v in enumerate(enc_bytes))
        recovered_src = zlib.decompress(dec_bytes).decode("utf-8")
        ast.parse(recovered_src)
        return True

    def load_vault_dict(self, vault_path, passphrase):
        """
        Đã sửa lỗi cắt byte (slice):
        - Header: blob[0:4] == b"NVC2"
        - Salt  : blob[4:20] (16 bytes)
        - IV    : blob[20:36] (16 bytes)
        - MAC   : blob[36:68] (32 bytes)
        - Data  : blob[68:]
        """
        with open(vault_path, "rb") as vf:
            blob = base64.b64decode(vf.read())
        if len(blob) < 68 or not blob.startswith(b"NVC2"):
            raise ValueError("Định dạng tệp khóa '.cat_source_vault.enc' không hợp lệ!")

        salt = blob[4:20]
        iv = blob[20:36]
        mac_stored = blob[36:68]
        ciphertext = blob[68:]

        enc_key, mac_key = self.derive_keys(passphrase, salt)
        mac_calc = hmac.new(mac_key, salt + iv + ciphertext, hashlib.sha256).digest()
        if not hmac.compare_digest(mac_stored, mac_calc):
            raise ValueError("Mật khẩu không chính xác hoặc tệp khóa '.cat_source_vault.enc' đã bị thay đổi!")

        plain_comp = self.stream_cipher_crypt(ciphertext, enc_key, iv)
        raw_json = zlib.decompress(plain_comp).decode("utf-8")
        return json.loads(raw_json)

    def save_vault_dict(self, vault_path, passphrase, vault_dict):
        salt = secrets.token_bytes(16)
        iv = secrets.token_bytes(16)
        enc_key, mac_key = self.derive_keys(passphrase, salt)

        raw_json = json.dumps(vault_dict, ensure_ascii=False).encode("utf-8")
        plain_comp = zlib.compress(raw_json, level=9)
        ciphertext = self.stream_cipher_crypt(plain_comp, enc_key, iv)
        mac_tag = hmac.new(mac_key, salt + iv + ciphertext, hashlib.sha256).digest()

        final_blob = b"NVC2" + salt + iv + mac_tag + ciphertext
        tmp_v = vault_path + ".tmp"
        with open(tmp_v, "wb") as vf:
            vf.write(base64.b64encode(final_blob))
        os.replace(tmp_v, vault_path)

    def inspect_status(self, project_root):
        project_root = self.auto_detect_project_root(project_root)
        status_lines = [f"📍 Thư mục gốc dự án đã nhận diện: {project_root}"]

        vault_path = os.path.join(project_root, ".cat_source_vault.enc")
        has_vault = os.path.isfile(vault_path)
        status_lines.append(f"📦 Kho lưu trữ gốc (.cat_source_vault.enc): {'ĐÃ CÓ (Sẵn sàng gỡ rối 2 chiều)' if has_vault else 'CHƯA TẠO (Sẽ tự tạo khi bấm Làm Rối)'}")

        active_files = self.resolve_active_cat_files(project_root)
        status_lines.append(f"🔎 Kết quả quét toàn bộ mã nguồn: Đã tìm thấy {len(active_files)}/2 tệp Mèo Lỏng AI:")

        for idx, rel_p in enumerate(active_files, start=1):
            full_p = os.path.join(project_root, rel_p)
            size_kb = round(os.path.getsize(full_p) / 1024.0, 1) if os.path.isfile(full_p) else 0
            with open(full_p, "r", encoding="utf-8", errors="replace") as f:
                head = f.read(360)
            role_lbl = "Tệp 1 (Frontend JS - Vật lý & Giao diện Mèo)" if rel_p.endswith(".js") else "Tệp 2 (Backend PY - Động cơ AI Mèo)"
            if SHIELD_SIGNATURE in head or "NIVIDA-CAT-SHIELD-OBFUSCATED" in head:
                status_lines.append(f"  [{idx}] {rel_p} ({size_kb} KB) — {role_lbl}: 🔒 ĐANG BẬT KHIÊN LÀM RỐI BẢO MẬT")
            else:
                status_lines.append(f"  [{idx}] {rel_p} ({size_kb} KB) — {role_lbl}: 🔓 ĐANG Ở DẠNG MÃ GỐC SẠCH")
        return "\n".join(status_lines)

    def obfuscate_cat_files(self, project_root, passphrase):
        project_root = self.auto_detect_project_root(project_root)
        target_files = self.resolve_active_cat_files(project_root)
        if not target_files:
            raise ValueError("Không tìm thấy tệp Mèo AI nào trong toàn bộ thư mục dự án!")

        vault_path = os.path.join(project_root, ".cat_source_vault.enc")
        vault_dict = {}
        if os.path.exists(vault_path):
            try:
                vault_dict = self.load_vault_dict(vault_path, passphrase)
            except Exception:
                # Nếu các tệp trên đĩa đang là mã gốc sạch mà file vault cũ bị lỗi từ phiên bản trước -> Tạo mới vault
                all_clean = True
                for rel_p in target_files:
                    with open(os.path.join(project_root, rel_p), "r", encoding="utf-8", errors="ignore") as rf:
                        if "NIVIDA-CAT-SHIELD-OBFUSCATED" in rf.read(400):
                            all_clean = False
                if all_clean:
                    vault_dict = {}
                else:
                    raise

        staged_outputs = {}
        for rel_p in target_files:
            full_p = os.path.join(project_root, rel_p)
            with open(full_p, "r", encoding="utf-8") as f:
                src = f.read()

            base_name = os.path.basename(rel_p)
            if SHIELD_SIGNATURE not in src and "NIVIDA-CAT-SHIELD-OBFUSCATED" not in src:
                vault_dict[rel_p] = src
                vault_dict[base_name] = src
            elif rel_p in vault_dict:
                src = vault_dict[rel_p]
            elif base_name in vault_dict:
                src = vault_dict[base_name]
                vault_dict[rel_p] = src
            else:
                raise RuntimeError(f"Tệp '{rel_p}' đang ở trạng thái làm rối nhưng không có bản gốc trong kho khóa!")

            if rel_p.endswith(".js"):
                obf_code = self.build_js_polymorphic_wrapper(src)
            elif rel_p.endswith(".py"):
                obf_code = self.build_py_polymorphic_wrapper(src)
                self.verify_py_wrapper_self_test(obf_code)
            else:
                continue

            staged_outputs[rel_p] = obf_code

        self.save_vault_dict(vault_path, passphrase, vault_dict)

        processed = []
        for rel_p, obf_code in staged_outputs.items():
            full_p = os.path.join(project_root, rel_p)
            tmp_p = full_p + ".tmp"
            with open(tmp_p, "w", encoding="utf-8", newline="\n") as f:
                f.write(obf_code)
            os.replace(tmp_p, full_p)
            bak_p = full_p + ".bak"
            if os.path.exists(bak_p):
                try:
                    os.remove(bak_p)
                except Exception:
                    pass
            processed.append(rel_p)

        return processed, vault_path

    def deobfuscate_cat_files(self, project_root, passphrase):
        project_root = self.auto_detect_project_root(project_root)
        vault_path = os.path.join(project_root, ".cat_source_vault.enc")
        if not os.path.isfile(vault_path):
            raise ValueError("Không tìm thấy tệp kho lưu trữ '.cat_source_vault.enc' trong thư mục dự án!")

        vault_dict = self.load_vault_dict(vault_path, passphrase)
        active_files = self.resolve_active_cat_files(project_root, auto_create_missing_py=False)

        # Bổ sung mọi đường dẫn đã lưu trong vault nếu tệp trên ổ đĩa từng bị di chuyển
        for k in vault_dict.keys():
            if ("/" in k or "\\" in k) and k not in active_files:
                active_files.append(k)

        restored = []
        for rel_p in active_files:
            base_name = os.path.basename(rel_p)
            clean_src = vault_dict.get(rel_p) or vault_dict.get(base_name)
            if not clean_src:
                continue
            full_p = os.path.join(project_root, rel_p)
            os.makedirs(os.path.dirname(full_p), exist_ok=True)
            tmp_p = full_p + ".tmp"
            with open(tmp_p, "w", encoding="utf-8", newline="\n") as f:
                f.write(clean_src)
            os.replace(tmp_p, full_p)
            restored.append(rel_p)

        return restored

    def clean_unused_recycled_and_bak(self, project_root):
        project_root = self.auto_detect_project_root(project_root)
        removed_items = []
        rec_dir = os.path.join(project_root, "recycled_cat_core")
        if os.path.isdir(rec_dir):
            shutil.rmtree(rec_dir, ignore_errors=True)
            removed_items.append("Thư mục recycled_cat_core/")

        bak_cnt = 0
        for curr_root, dirs, files in os.walk(project_root):
            for d in list(dirs):
                if d == "__pycache__":
                    shutil.rmtree(os.path.join(curr_root, d), ignore_errors=True)
            for fn in files:
                if fn.endswith(".bak"):
                    try:
                        os.remove(os.path.join(curr_root, fn))
                        bak_cnt += 1
                    except Exception:
                        pass
        if bak_cnt > 0:
            removed_items.append(f"{bak_cnt} tệp .bak")
        return removed_items


class CatObfuscatorGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.engine = TwoWayCatObfuscatorV25()
        detected_root = self.engine.auto_detect_project_root(".")
        self.setWindowTitle("🐱 Nivida Cat Shield V2.5 - Quét Toàn Bộ Mã Nguồn & Mã Hóa Đúng 2 Tệp Mèo Lỏng AI")
        self.resize(940, 650)
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            QLineEdit, QPlainTextEdit {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid #475569;
                border-radius: 8px;
                padding: 8px;
                font-family: 'Consolas', monospace;
            }
            QPushButton {
                border-radius: 8px;
                padding: 11px 16px;
                font-weight: bold;
                color: #ffffff;
            }
        """)
        self.init_ui(detected_root)
        self.refresh_status()

    def init_ui(self, default_root):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        dir_row = QHBoxLayout()
        dir_row.addWidget(QLabel("📁 Thư Mục Dự Án:"))
        self.dir_inp = QLineEdit(default_root)
        dir_row.addWidget(self.dir_inp, 1)
        btn_browse = QPushButton("Chọn...")
        btn_browse.setStyleSheet("background-color: #0284c7;")
        btn_browse.clicked.connect(self.browse_dir)
        dir_row.addWidget(btn_browse)

        btn_check = QPushButton("🔍 Quét Toàn Bộ Mã Nguồn Tìm 2 Tệp Mèo")
        btn_check.setStyleSheet("background-color: #475569;")
        btn_check.clicked.connect(self.refresh_status)
        dir_row.addWidget(btn_check)
        layout.addLayout(dir_row)

        key_row = QHBoxLayout()
        key_row.addWidget(QLabel("🔑 Mật Khẩu Khóa 2 Chiều (PBKDF2-HMAC):"))
        self.pass_inp = QLineEdit("NividaCatSecret2026")
        key_row.addWidget(self.pass_inp, 1)

        btn_clean_old = QPushButton("🗑️ Dọn Sạch 'recycled_cat_core' & .bak Rác")
        btn_clean_old.setStyleSheet("background-color: #dc2626;")
        btn_clean_old.clicked.connect(self.remove_recycled_folder)
        key_row.addWidget(btn_clean_old)
        layout.addLayout(key_row)

        btn_row = QHBoxLayout()
        btn_lock = QPushButton("🔒 CHIỀU 1: QUÉT & LÀM RỐI ĐÚNG 2 TỆP MÈO (CHỐNG AI & CHẠY APP.PY TRỰC TIẾP)")
        btn_lock.setStyleSheet("background-color: #7c3aed; font-size: 13px;")
        btn_lock.clicked.connect(self.run_lock)

        btn_unlock = QPushButton("🔓 CHIỀU 2: GỠ RỐI VỀ MÃ GỐC SẠCH 100% (ĐỂ CHỈNH SỬA / NẠP PATCH)")
        btn_unlock.setStyleSheet("background-color: #16a34a; font-size: 13px;")
        btn_unlock.clicked.connect(self.run_unlock)

        btn_row.addWidget(btn_lock)
        btn_row.addWidget(btn_unlock)
        layout.addLayout(btn_row)

        layout.addWidget(QLabel("📋 Kết Quả Quét Cây Thư Mục & Xem Trước Mã Nguồn 2 Tệp Mèo:"))
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        layout.addWidget(self.log_box, 1)

    def browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Dự Án", self.dir_inp.text())
        if d:
            detected = self.engine.auto_detect_project_root(d)
            self.dir_inp.setText(detected)
            self.refresh_status()

    def refresh_status(self):
        raw_root = self.dir_inp.text().strip()
        detected_root = self.engine.auto_detect_project_root(raw_root)
        if detected_root != raw_root and os.path.isdir(detected_root):
            self.dir_inp.setText(detected_root)

        if not os.path.isdir(detected_root):
            return
        st = self.engine.inspect_status(detected_root)
        self.log_box.setPlainText(
            "=== TRẠNG THÁI BẢO MẬT 2 TỆP MÈO LỎNG AI (V2.5 - QUÉT TOÀN BỘ MÃ NGUỒN) ===\n"
            + st
            + "\n\n💡 CƠ CHẾ MỚI ĐÃ KÍCH HOẠT:\n"
            "- Tự động duyệt toàn bộ cây thư mục dự án (os.walk) và nhận diện chữ ký AST/Code của đúng 2 tệp Mèo:\n"
            "  1) core/cat_widget.js (Giao diện, Vật lý Mèo Lỏng & Kịch bản săn hàng)\n"
            "  2) ai_engine/cat_assistant_engine.py (Động cơ xử lý ngôn ngữ & Tìm kiếm sản phẩm cho Mèo)\n"
            "- Đã sửa lỗi cắt byte (blob[4:20], blob[20:36], blob[36:68]) trong kho lưu trữ 2 chiều '.cat_source_vault.enc'."
        )

    def remove_recycled_folder(self):
        root = self.dir_inp.text().strip()
        ans = QMessageBox.question(
            self, "Xác nhận dọn dẹp bảo mật",
            "Bạn có muốn xóa thư mục 'recycled_cat_core/' (không dùng nữa), xóa toàn bộ tệp '.bak' và '__pycache__' để bảo mật tuyệt đối không?",
            QMessageBox.Yes | QMessageBox.No
        )
        if ans == QMessageBox.Yes:
            removed = self.engine.clean_unused_recycled_and_bak(root)
            msg = "Đã xóa sạch: " + ", ".join(removed) if removed else "Dự án đã sạch sẽ, không còn tệp rác!"
            QMessageBox.information(self, "Hoàn Tất Dọn Dẹp", msg)
            self.refresh_status()

    def run_lock(self):
        root = self.dir_inp.text().strip()
        pw = self.pass_inp.text().strip()
        if not pw:
            QMessageBox.warning(self, "Thiếu mật khẩu", "Vui lòng nhập mật khẩu khóa 2 chiều!")
            return
        try:
            detected_root = self.engine.auto_detect_project_root(root)
            self.dir_inp.setText(detected_root)
            files, vault_p = self.engine.obfuscate_cat_files(detected_root, pw)

            previews = []
            for rel_f in files:
                fp = os.path.join(detected_root, rel_f)
                if os.path.isfile(fp):
                    with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                        previews.append(f"=== [{rel_f}] ===\n" + f.read()[:420] + "\n...")

            st = self.engine.inspect_status(detected_root)
            self.log_box.setPlainText(
                f"✅ ĐÃ QUÉT & LÀM RỐI ĐA TẦNG ĐÚNG {len(files)} TỆP MÈO:\n"
                + "\n".join(f"  - {x}" for x in files)
                + f"\n\n{st}\n\n"
                + "--- XEM TRƯỚC MÃ ĐÃ LÀM RỐI ---\n"
                + "\n\n".join(previews)
            )
            QMessageBox.information(
                self, "Đã Làm Rối Thành Công 2 Tệp Mèo",
                f"Đã tìm thấy và mã hóa bảo mật thành công {len(files)} tệp làm nên con Mèo:\n- "
                + "\n- ".join(files)
                + "\n\nWeb và 'py app.py' chạy trực tiếp bình thường 100%!"
            )
        except Exception as e:
            QMessageBox.critical(self, "Lỗi Làm Rối", str(e))

    def run_unlock(self):
        root = self.dir_inp.text().strip()
        pw = self.pass_inp.text().strip()
        try:
            detected_root = self.engine.auto_detect_project_root(root)
            self.dir_inp.setText(detected_root)
            restored = self.engine.deobfuscate_cat_files(detected_root, pw)
            st = self.engine.inspect_status(detected_root)
            self.log_box.setPlainText(
                f"🔓 ĐÃ XÁC THỰC HMAC & KHÔI PHỤC MÃ GỐC SẠCH 100% ({len(restored)} TỆP MÈO):\n"
                + "\n".join(f"  - {x}" for x in restored)
                + f"\n\n{st}"
            )
            QMessageBox.information(
                self, "Đã Khôi Phục Mã Gốc",
                f"Đã gỡ rối và khôi phục {len(restored)} tệp Mèo về mã nguồn sạch nguyên bản:\n- " + "\n- ".join(restored)
            )
        except Exception as e:
            QMessageBox.critical(self, "Lỗi Gỡ Rối", str(e))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = CatObfuscatorGUI()
    w.show()
    sys.exit(app.exec())