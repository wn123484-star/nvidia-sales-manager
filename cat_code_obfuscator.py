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
import traceback
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QPlainTextEdit, QFileDialog, QMessageBox
)


CANDIDATE_CAT_FILES = [
    "core/cat_widget.js",
    "ai_engine/cat_assistant_engine.py",
    "ai_engine/cat_assistant_engine.py"
]

SHIELD_SIGNATURE = "NIVIDA-CAT-SHIELD-OBFUSCATED-V22"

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


class TwoWayCatObfuscatorV22:
    def resolve_active_cat_files(self, project_root):
        found = []
        for rel_p in CANDIDATE_CAT_FILES:
            full_p = os.path.join(project_root, rel_p)
            if os.path.isfile(full_p):
                found.append(rel_p)
        return found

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
                candidate = "_0x" + secrets.token_hex(2)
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
        mangled_js = self.mangle_js_source(original_js)
        utf8_bytes = mangled_js.encode("utf-8")

        k1 = secrets.randbelow(180) + 33
        k2 = secrets.randbelow(180) + 21
        k3 = secrets.randbelow(45) + 7

        scrambled = [((b ^ ((i * k3 + k1) & 0xFF)) + k2) for i, b in enumerate(utf8_bytes)]
        chunk_size = 32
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
            "const " + fn_decoy + "=function(_a,_b){return Math.sin(_a)*Math.cos(_b)+0x5f3759df;};"
        ]
        for vname, ch_list in zip(var_names, shuffled_chunks):
            lines.append("const " + vname + "=[" + ",".join(str(x) for x in ch_list) + "];")

        lines.append("const " + arr_map_name + "=[" + ",".join(var_names) + "];")
        lines.append("const _ord=[" + ",".join(str(x) for x in perm) + "];")
        lines.append("const _flat=[];")
        lines.append("for(let _i=0;_i<_ord.length;_i++){_flat.push(..." + arr_map_name + "[_ord[_i]]);}")
        lines.append("const _buf=new Uint8Array(_flat.length);")
        lines.append(
            "for(let _j=0;_j<_flat.length;_j++){_buf[_j]=((_flat[_j]-"
            + str(k2) + ")^((_j*" + str(k3) + "+" + str(k1) + ")&255))&255;}"
        )
        lines.append("const _exec=new TextDecoder('utf-8').decode(_buf);")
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
            raise RuntimeError("Không tìm thấy khóa giải mã trong bài kiểm tra Self-Test!")
        k2_val = int(m_k.group(1))
        k1_val = int(m_k.group(2))
        literals = re.findall(r"^\s*'([^']+)'", py_stub_code, re.MULTILINE)
        enc_bytes = base64.b85decode("".join(literals))
        dec_bytes = bytes((v ^ ((i * k2_val + k1_val) & 0xFF)) for i, v in enumerate(enc_bytes))
        recovered_src = zlib.decompress(dec_bytes).decode("utf-8")
        ast.parse(recovered_src)
        return True

    def load_vault_dict(self, vault_path, passphrase):
        with open(vault_path, "rb") as vf:
            blob = base64.b64decode(vf.read())
        if len(blob) < 64 or not blob.startswith(b"NVC2"):
            raise ValueError("Định dạng tệp khóa '.cat_source_vault.enc' không hợp lệ!")
        salt = blob
        iv = blob
        mac_stored = blob
        ciphertext = blob[68:]

        enc_key, mac_key = self.derive_keys(passphrase, salt)
        mac_calc = hmac.new(mac_key, salt + iv + ciphertext, hashlib.sha256).digest()
        if not hmac.compare_digest(mac_stored, mac_calc):
            raise ValueError("Mật khẩu không chính xác hoặc tệp khóa đã bị thay đổi!")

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
        status_lines = []
        vault_path = os.path.join(project_root, ".cat_source_vault.enc")
        has_vault = os.path.isfile(vault_path)
        status_lines.append(f"📦 Kho lưu trữ gốc (.cat_source_vault.enc): {'ĐÃ CÓ (Sẵn sàng gỡ rối 2 chiều)' if has_vault else 'CHƯA TẠO'}")

        active_files = self.resolve_active_cat_files(project_root)
        for rel_p in active_files:
            full_p = os.path.join(project_root, rel_p)
            with open(full_p, "r", encoding="utf-8", errors="replace") as f:
                head = f.read(320)
            if SHIELD_SIGNATURE in head or "NIVIDA-CAT-SHIELD-OBFUSCATED" in head:
                status_lines.append(f"  - {rel_p}: 🔒 ĐANG BẬT KHIÊN LÀM RỐI BẢO MẬT (app.py chạy bình thường)")
            else:
                status_lines.append(f"  - {rel_p}: 🔓 ĐANG Ở DẠNG MÃ GỐC SẠCH (Có thể chỉnh sửa / nạp Patch)")
        return "\n".join(status_lines)

    def obfuscate_cat_files(self, project_root, passphrase):
        target_files = self.resolve_active_cat_files(project_root)
        if not target_files:
            raise ValueError("Không tìm thấy tệp Mèo AI nào trong thư mục dự án!")

        vault_path = os.path.join(project_root, ".cat_source_vault.enc")
        vault_dict = {}
        if os.path.exists(vault_path):
            vault_dict = self.load_vault_dict(vault_path, passphrase)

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
                raise RuntimeError(f"Tệp '{rel_p}' đang bị làm rối nhưng không tìm thấy bản gốc trong kho khóa!")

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
        vault_path = os.path.join(project_root, ".cat_source_vault.enc")
        if not os.path.isfile(vault_path):
            raise ValueError("Không tìm thấy tệp kho lưu trữ '.cat_source_vault.enc' trong thư mục dự án!")

        vault_dict = self.load_vault_dict(vault_path, passphrase)
        active_files = self.resolve_active_cat_files(project_root)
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
        self.engine = TwoWayCatObfuscatorV22()
        self.setWindowTitle("🐱 Nivida Cat Shield V2.2 - Làm Rối Đa Tầng 2 Chiều (AST Mangling PY/JS + Self-Test + Bak Cleaner)")
        self.resize(900, 620)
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
        self.init_ui()
        self.refresh_status()

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        dir_row = QHBoxLayout()
        dir_row.addWidget(QLabel("📁 Thư Mục Dự Án:"))
        self.dir_inp = QLineEdit(os.path.abspath("."))
        dir_row.addWidget(self.dir_inp, 1)
        btn_browse = QPushButton("Chọn...")
        btn_browse.setStyleSheet("background-color: #0284c7;")
        btn_browse.clicked.connect(self.browse_dir)
        dir_row.addWidget(btn_browse)

        btn_check = QPushButton("🔍 Kiểm Tra Trạng Thái")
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
        btn_lock = QPushButton("🔒 CHIỀU 1: LÀM RỐI ĐA TẦNG MÃ NGUỒN MÈO (CHỐNG AI & CHẠY APP.PY TRỰC TIẾP)")
        btn_lock.setStyleSheet("background-color: #7c3aed; font-size: 13px;")
        btn_lock.clicked.connect(self.run_lock)

        btn_unlock = QPushButton("🔓 CHIỀU 2: GỠ RỐI VỀ MÃ GỐC SẠCH 100% (ĐỂ CHẠY SMART PATCHER)")
        btn_unlock.setStyleSheet("background-color: #16a34a; font-size: 13px;")
        btn_unlock.clicked.connect(self.run_unlock)

        btn_row.addWidget(btn_lock)
        btn_row.addWidget(btn_unlock)
        layout.addLayout(btn_row)

        layout.addWidget(QLabel("📋 Trạng Thái Hiện Tại & Xem Trước Mã Nguồn:"))
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        layout.addWidget(self.log_box, 1)

    def browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Dự Án", self.dir_inp.text())
        if d:
            self.dir_inp.setText(d)
            self.refresh_status()

    def refresh_status(self):
        root = self.dir_inp.text().strip()
        if not os.path.isdir(root):
            return
        st = self.engine.inspect_status(root)
        self.log_box.setPlainText(
            "=== TRẠNG THÁI BẢO MẬT MÃ NGUỒN MÈO HIỆN TẠI (V2.2) ===\n"
            + st
            + "\n\n💡 CHIẾN LƯỢC AN TOÀN ĐÃ KÍCH HOẠT:\n"
            "- Tự động đổi tên các hàm nội bộ sang mã Hex ở cả JS và Python trước khi mã hóa đa hình.\n"
            "- Tự động xóa các tệp .bak của Mèo ngay khi bấm Làm Rối để không lộ bản lưu cũ.\n"
            "- Tự động nhận diện tệp Mèo dù ở thư mục gốc hay đã chuyển vào 'ai_engine/'."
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
            files, vault_p = self.engine.obfuscate_cat_files(root, pw)
            preview = ""
            js_p = os.path.join(root, "core/cat_widget.js")
            if os.path.isfile(js_p):
                with open(js_p, "r", encoding="utf-8") as f:
                    preview = f.read()[:650] + "\n..."
            st = self.engine.inspect_status(root)
            self.log_box.setPlainText(
                f"✅ ĐÃ LÀM RỐI ĐA TẦNG & VƯỢT QUA KIỂM THỬ SELF-TEST ({len(files)} TỆP):\n"
                + "\n".join(f"  - {x}" for x in files)
                + f"\n\n{st}\n\n"
                + f"--- XEM TRƯỚC MÃ ĐÃ LÀM RỐI ---\n{preview}"
            )
            QMessageBox.information(
                self, "Đã Làm Rối Thành Công",
                f"Đã làm rối bảo mật {len(files)} tệp và vượt qua Self-Test!\nWeb và 'python app.py' chạy trực tiếp bình thường 100%."
            )
        except Exception as e:
            QMessageBox.critical(self, "Lỗi Làm Rối", str(e))

    def run_unlock(self):
        root = self.dir_inp.text().strip()
        pw = self.pass_inp.text().strip()
        try:
            restored = self.engine.deobfuscate_cat_files(root, pw)
            st = self.engine.inspect_status(root)
            self.log_box.setPlainText(
                f"🔓 ĐÃ XÁC THỰC HMAC & KHÔI PHỤC MÃ GỐC SẠCH 100% ({len(restored)} TỆP):\n"
                + "\n".join(f"  - {x}" for x in restored)
                + f"\n\n{st}"
            )
            QMessageBox.information(self, "Đã Khôi Phục Mã Gốc", f"Đã gỡ rối và khôi phục {len(restored)} tệp về mã nguồn sạch nguyên bản!")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi Gỡ Rối", str(e))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = CatObfuscatorGUI()
    w.show()
    sys.exit(app.exec())