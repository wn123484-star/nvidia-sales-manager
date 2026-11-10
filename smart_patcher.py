import sys
import os
import re
import ast
import json
import time
import datetime
import shutil
import difflib
import textwrap
import traceback
import posixpath
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QPushButton, QLabel, QLineEdit, QPlainTextEdit,
    QFileDialog, QMessageBox, QSplitter, QComboBox
)
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPixmap, QPainter, QColor, QIcon, QPen, QBrush, QLinearGradient


VAULT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smart_backups_vault.json")
LAYOUT_MAP_FILENAME = ".project_layout_map.json"

SUPPORTED_CODE_EXTENSIONS = (
    ".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
    ".vue", ".svelte", ".astro",
    ".html", ".htm", ".css", ".scss", ".less",
    ".c", ".cpp", ".cc", ".cxx", ".h", ".hpp", ".ino",
    ".cs", ".java", ".kt", ".swift", ".go", ".rs", ".php", ".rb", ".lua", ".dart",
    ".sql", ".prisma", ".graphql", ".proto",
    ".json", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".env",
    ".sh", ".bash", ".bat", ".ps1", ".cmake", ".dockerfile", ".txt", ".md", ".xml", ".spec"
)

STANDARD_PROMPT_TEMPLATE = "\n".join([
    "=== BỘ KHUNG PROMPT CHUẨN V5.0 ĐỂ AI TẠO GÓI UPDATE ĐA NGÔN NGỮ & ĐA ĐỊNH DẠNG ===",
    "",
    "Tôi đang sử dụng công cụ 'AI Smart Vibe-Coding Studio V5.0' để cập nhật mã nguồn tự động.",
    "Thay vì gửi lại toàn bộ các tệp dài, bạn hãy xuất ra gói cập nhật theo đúng cú pháp chuẩn dưới đây:",
    "",
    "[QUY TẮC CÚ PHÁP BẮT BUỘC]",
    "1. Mỗi khối sửa đổi phải bắt đầu bằng === PATCH_START === và kết thúc bằng === PATCH_END ===.",
    "2. TARGET_FILE: Đường dẫn tương đối từ thư mục gốc dự án tới tệp cần sửa (dùng dấu /, không có dấu / ở đầu).",
    "3. ACTION: Sử dụng 1 trong các lệnh hợp lệ sau:",
    "- ADD_IMPORT      : Thêm dòng import / #include / using vào đầu tệp .py, .cpp, .h, .cs, .js, .ts, .java (TARGET_NAME: ALL).",
    "- REPLACE_METHOD  : Ghi đè hoặc thêm mới 1 hàm bên trong Class của Python / JS / TS / C++ / C# / Java / PHP (TARGET_NAME: Tên_Class.tên_hàm hoặc Tên_Class::tên_hàm).",
    "- REPLACE_FUNC    : Ghi đè hoặc thêm mới 1 hàm độc lập, biến toàn cục, hoặc bảng/hàm SQL (TARGET_NAME: tên_hàm_hoặc_biến).",
    "- REPLACE_CLASS   : Ghi đè hoặc thêm mới 1 Class/Struct/Interface hoặc 1 selector CSS (TARGET_NAME: Tên_Class_Hoặc_Selector).",
    "- REPLACE_TAG     : Ghi đè 1 thẻ HTML/Vue/Svelte theo id, class hoặc tên thẻ (TARGET_NAME: id_thẻ, .tên_class, hoặc <script>/<template>/<style>).",
    "- REPLACE_SNIPPET : Sửa chính xác 1 hoặc nhiều đoạn code nhỏ bên trong tệp bất kỳ bằng vách ngăn === FIND === và === REPLACE === (TARGET_NAME: mô_tả_vị_trí).",
    "- INSERT_AFTER    : Chèn thêm đoạn code mới ngay phía sau dòng/khối khớp với === ANCHOR === (TARGET_NAME: mô_tả_vị_trí).",
    "- INSERT_BEFORE   : Chèn thêm đoạn code mới ngay phía trước dòng/khối khớp với === ANCHOR === (TARGET_NAME: mô_tả_vị_trí).",
    "- DELETE_TARGET   : Xóa bỏ 1 hàm, method, class hoặc thẻ HTML khỏi tệp (TARGET_NAME: tên_đối_tượng_cần_xóa).",
    "- REPLACE_FILE    : Ghi đè toàn bộ nội dung tệp (TARGET_NAME: ALL).",
    "4. Quy tắc viết code bên trong cặp thẻ <<< CODE và >>> END_CODE:",
    "- Viết đầy đủ toàn bộ hàm/method/class/tag từ dòng đầu tiên đến dòng đóng cuối cùng.",
    "- Tuyệt đối không viết ghi chú bằng dấu # hoặc // trong code (trừ tiền xử lý #include, #pragma, #define của C/C++).",
    "",
    "[CÁC MẪU VÍ DỤ CHUẨN (FEW-SHOT EXAMPLES) ĐỂ AI LÀM THEO]",
    "",
    "--- MẪU 1: Sửa 1 Method trong Class (Python / JS / TS / C# / C++) ---",
    "=== PATCH_START ===",
    "TARGET_FILE: services/cart_manager.py",
    "ACTION: REPLACE_METHOD",
    "TARGET_NAME: CartManager.calculate_total",
    "<<< CODE",
    "def calculate_total(self, discount=0):",
    "    subtotal = sum(item['price'] * item['qty'] for item in self.items)",
    "    return max(0, subtotal - discount)",
    ">>> END_CODE",
    "=== PATCH_END ===",
    "",
    "--- MẪU 2: Sửa 1 Hàm hoặc Method trong C++ / C# ---",
    "=== PATCH_START ===",
    "TARGET_FILE: src/engine/PhysicsSolver.cpp",
    "ACTION: REPLACE_METHOD",
    "TARGET_NAME: PhysicsSolver::UpdateStep",
    "<<< CODE",
    "void PhysicsSolver::UpdateStep(float deltaTime) {",
    "    if (deltaTime <= 0.0f) return;",
    "    this->currentVelocity += this->gravity * deltaTime;",
    "    this->position += this->currentVelocity * deltaTime;",
    "}",
    ">>> END_CODE",
    "=== PATCH_END ===",
    "",
    "--- MẪU 3: Sửa 1 hoặc nhiều đoạn nhỏ trong hàm dài bằng REPLACE_SNIPPET ---",
    "=== PATCH_START ===",
    "TARGET_FILE: core/main.js",
    "ACTION: REPLACE_SNIPPET",
    "TARGET_NAME: setupHeaderState",
    "<<< CODE",
    "=== FIND ===",
    "const maxItems = 5;",
    "=== REPLACE ===",
    "const maxItems = 10;",
    ">>> END_CODE",
    "=== PATCH_END ===",
    "",
    "--- MẪU 4: Chèn thêm code sau một mốc bằng INSERT_AFTER ---",
    "=== PATCH_START ===",
    "TARGET_FILE: core/server.py",
    "ACTION: INSERT_AFTER",
    "TARGET_NAME: register_blueprints",
    "<<< CODE",
    "=== ANCHOR ===",
    "app.register_blueprint(home_bp, url_prefix='/api/home')",
    "=== INSERT ===",
    "app.register_blueprint(analytics_bp, url_prefix='/api/analytics')",
    ">>> END_CODE",
    "=== PATCH_END ==="
])

PRESET_TREES = {
    "syncspace_web": "\n".join([
        "WebPlatform_Project/",
        "│",
        "├── app.py",
        "├── requirements.txt",
        "├── core/",
        "│   ├── server.py",
        "│   ├── global.css",
        "│   └── main.js",
        "└── services/",
        "    └── home/",
        "        ├── api.py",
        "        ├── index.html",
        "        └── home.js"
    ]),
    "cpp_game_engine": "\n".join([
        "CppEngine_Project/",
        "│",
        "├── CMakeLists.txt",
        "├── include/",
        "│   ├── Engine.hpp",
        "│   └── Entity.hpp",
        "└── src/",
        "    ├── main.cpp",
        "    ├── Engine.cpp",
        "    └── Entity.cpp"
    ]),
    "csharp_dotnet": "\n".join([
        "DotNetApp_Project/",
        "│",
        "├── Program.cs",
        "├── appsettings.json",
        "├── Controllers/",
        "│   └── OrderController.cs",
        "└── Services/",
        "    └── PaymentService.cs"
    ])
}

STUDIO_STYLESHEET = "\n".join([
    "QMainWindow, QWidget {",
    "    background-color: #0f172a;",
    "    color: #f8fafc;",
    "    font-family: 'Segoe UI', sans-serif;",
    "    font-size: 13px;",
    "}",
    "QTabWidget::pane {",
    "    border: 2px solid #334155;",
    "    border-radius: 10px;",
    "    background: #1e293b;",
    "    padding: 8px;",
    "}",
    "QTabBar::tab {",
    "    background: #1e293b;",
    "    color: #94a3b8;",
    "    font-weight: bold;",
    "    padding: 10px 14px;",
    "    border-top-left-radius: 8px;",
    "    border-top-right-radius: 8px;",
    "    margin-right: 4px;",
    "}",
    "QTabBar::tab:selected {",
    "    background: #0284c7;",
    "    color: #ffffff;",
    "}",
    "QLineEdit, QPlainTextEdit, QComboBox {",
    "    background-color: #0f172a;",
    "    color: #e2e8f0;",
    "    border: 1px solid #475569;",
    "    border-radius: 8px;",
    "    padding: 8px;",
    "    font-family: 'Consolas', 'Courier New', monospace;",
    "    font-size: 13px;",
    "}",
    "QPushButton {",
    "    background-color: #0284c7;",
    "    color: #ffffff;",
    "    border: none;",
    "    border-radius: 8px;",
    "    padding: 9px 14px;",
    "    font-weight: bold;",
    "}",
    "QPushButton:hover {",
    "    background-color: #0369a1;",
    "}",
    "QPushButton:disabled {",
    "    background-color: #334155;",
    "    color: #64748b;",
    "}",
    "QLabel {",
    "    font-weight: bold;",
    "    color: #cbd5e1;",
    "}"
])


def read_text_file_safe(filepath):
    for enc in ("utf-8", "utf-8-sig", "cp1258", "cp1252", "latin-1"):
        try:
            with open(filepath, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def write_text_file_atomic(filepath, content):
    parent = os.path.dirname(os.path.abspath(filepath))
    os.makedirs(parent, exist_ok=True)
    tmp_path = f"{filepath}.tmp_{os.getpid()}_{int(time.time() * 1000)}"
    try:
        with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        os.replace(tmp_path, filepath)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass


def normalize_rel_posix(path_str):
    cleaned = str(path_str or "").strip().replace("\\", "/").lstrip("/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return posixpath.normpath(cleaned) if cleaned else ""


class SmartRelocationEngineV5:
    def parse_relocation_map_text(self, map_text):
        raw = str(map_text or "").strip()
        if not raw:
            return {}
        if raw.startswith("{"):
            data = json.loads(raw)
            out = {}
            for k, v in data.items():
                nk = normalize_rel_posix(k)
                nv = normalize_rel_posix(v)
                if nk and nv and nk != nv:
                    out[nk] = nv
            return out

        mapping = {}
        for line in raw.splitlines():
            clean = line.split("#")[0].strip()
            if not clean:
                continue
            for sep in ("->", "=>", ":", "="):
                if sep in clean:
                    left, right = clean.split(sep, 1)
                    nk = normalize_rel_posix(left.strip().strip("'\"`"))
                    nv = normalize_rel_posix(right.strip().strip("'\"`"))
                    if nk and nv and nk != nv:
                        mapping[nk] = nv
                    break
        return mapping

    def suggest_relocation_map_for_project(self, root_dir):
        if not os.path.isdir(root_dir):
            return ""
        ignore_root_files = {
            "app.py", "main.py", "manage.py", "wsgi.py", "asgi.py", "index.py",
            "requirements.txt", "package.json", "package-lock.json", "tsconfig.json",
            "dockerfile", "docker-compose.yml", ".gitignore", ".env", "readme.md",
            "cmakelists.txt", "makefile", "smart_patcher.py", "cat_code_obfuscator.py",
            "smart_backups_vault.json", LAYOUT_MAP_FILENAME
        }
        suggestions = []
        for fn in sorted(os.listdir(root_dir)):
            full_p = os.path.join(root_dir, fn)
            if not os.path.isfile(full_p):
                continue
            low = fn.lower()
            if low in ignore_root_files or low.startswith(".") or low.endswith(".bak"):
                continue

            if any(k in low for k in ("test", "qa_", "tester", "scenario", "spec")):
                suggestions.append(f"{fn} -> qa_testing/{fn}")
            elif any(k in low for k in ("engine", "assistant", "bot", "ai_", "model")):
                suggestions.append(f"{fn} -> ai_engine/{fn}")
            elif low.startswith("patch") and low.endswith((".txt", ".patch")):
                suggestions.append(f"{fn} -> patches_archive/{fn}")
            elif low.endswith((".html", ".htm")) and low not in ("index.html", "login.html"):
                suggestions.append(f"{fn} -> tools/{fn}")
            elif low.endswith(".py"):
                suggestions.append(f"{fn} -> modules/{fn}")

        if not suggestions:
            return (
                "# Nhập danh sách tệp cần di chuyển theo cú pháp: đường_dẫn_cũ -> đường_dẫn_mới\n"
                "# Ví dụ:\n"
                "cat_assistant_engine.py -> ai_engine/cat_assistant_engine.py\n"
                "auto_tester_gui.py -> qa_testing/auto_tester_gui.py\n"
                "qa_session_manager.py -> qa_testing/qa_session_manager.py\n"
                "qa_test_scenarios_40.py -> qa_testing/qa_test_scenarios_40.py\n"
                "tester_suite_p1.py -> qa_testing/tester_suite_p1.py\n"
                "tester_suite_p2.py -> qa_testing/tester_suite_p2.py\n"
                "standalone_terms_builder.html -> tools/standalone_terms_builder.html"
            )
        header = "# Bản đồ di chuyển tệp tự động đề xuất (Bạn có thể chỉnh sửa tự do trước khi bấm Phân Tích):\n"
        return header + "\n".join(suggestions)

    def compute_relative_link(self, from_file_rel, to_file_rel, keep_dot_slash=True):
        from_dir = posixpath.dirname(normalize_rel_posix(from_file_rel))
        to_norm = normalize_rel_posix(to_file_rel)
        rel = posixpath.relpath(to_norm, from_dir if from_dir else ".")
        if keep_dot_slash and not rel.startswith(".") and not rel.startswith("/"):
            rel = "./" + rel
        return rel

    def py_file_to_module_dotted(self, rel_py):
        norm = normalize_rel_posix(rel_py)
        if norm.endswith(".py"):
            norm = norm[:-3]
        if norm.endswith("/__init__"):
            norm = norm[:-9]
        return norm.replace("/", ".")

    def rewrite_file_references_for_move_map(self, file_orig_rel, file_new_rel, content, move_map, all_project_files_set):
        updated = content
        changes_log = []
        is_py = file_orig_rel.lower().endswith((".py", ".pyw"))
        orig_dir = posixpath.dirname(file_orig_rel)
        new_dir = posixpath.dirname(file_new_rel)

        if is_py:
            for old_target, new_target in move_map.items():
                if not old_target.lower().endswith(".py"):
                    continue
                old_mod = self.py_file_to_module_dotted(old_target)
                new_mod = self.py_file_to_module_dotted(new_target)
                if not old_mod or not new_mod or old_mod == new_mod:
                    continue

                if file_new_rel != new_target and posixpath.dirname(file_new_rel) == posixpath.dirname(new_target) and "/" not in old_target:
                    continue

                pat_from = re.compile(rf"(^[ \t]*from\s+){re.escape(old_mod)}(\s+import\s+)", re.MULTILINE)
                if pat_from.search(updated):
                    updated = pat_from.sub(rf"\g<1>{new_mod}\g<2>", updated)
                    changes_log.append(f"Python Import: `from {old_mod} import ...` -> `from {new_mod} import ...`")

                pat_imp_as = re.compile(rf"(^[ \t]*import\s+){re.escape(old_mod)}(\s+as\s+[a-zA-Z0-9_]+)", re.MULTILINE)
                if pat_imp_as.search(updated):
                    updated = pat_imp_as.sub(rf"\g<1>{new_mod}\g<2>", updated)
                    changes_log.append(f"Python Import: `import {old_mod} as ...` -> `import {new_mod} as ...`")

                if "." not in old_mod and "." in new_mod:
                    pat_imp_plain = re.compile(rf"(^[ \t]*import\s+){re.escape(old_mod)}\b(?!\s+as\b)(?!\.)", re.MULTILINE)
                    if pat_imp_plain.search(updated):
                        updated = pat_imp_plain.sub(rf"\g<1>{new_mod} as {old_mod}", updated)
                        changes_log.append(f"Python Import: `import {old_mod}` -> `import {new_mod} as {old_mod}`")

        for old_target, new_target in move_map.items():
            old_abs_web = "/" + old_target
            new_abs_web = "/" + new_target

            for q in ('"', "'", "`"):
                old_lit = f"{q}{old_abs_web}{q}"
                new_lit = f"{q}{new_abs_web}{q}"
                if old_lit in updated:
                    updated = updated.replace(old_lit, new_lit)
                    changes_log.append(f"Link tuyệt đối: {old_lit} -> {new_lit}")

                for q_Param in ("?", "#"):
                    old_prefix = f"{q}{old_abs_web}{q_Param}"
                    new_prefix = f"{q}{new_abs_web}{q_Param}"
                    if old_prefix in updated:
                        updated = updated.replace(old_prefix, new_prefix)
                        changes_log.append(f"Link kèm tham số: {old_prefix}... -> {new_prefix}...")

                old_direct = f"{q}{old_target}{q}"
                new_direct = f"{q}{new_target}{q}"
                if old_direct in updated:
                    updated = updated.replace(old_direct, new_direct)
                    changes_log.append(f"Đường dẫn chuỗi: {old_direct} -> {new_direct}")

            old_rel_dot = self.compute_relative_link(file_orig_rel, old_target, keep_dot_slash=True)
            old_rel_nodot = self.compute_relative_link(file_orig_rel, old_target, keep_dot_slash=False)
            new_rel_dot = self.compute_relative_link(file_new_rel, new_target, keep_dot_slash=True)
            new_rel_nodot = self.compute_relative_link(file_new_rel, new_target, keep_dot_slash=False)

            for q in ('"', "'", "`"):
                if old_rel_dot != new_rel_dot:
                    old_tok = f"{q}{old_rel_dot}{q}"
                    new_tok = f"{q}{new_rel_dot}{q}"
                    if old_tok in updated:
                        updated = updated.replace(old_tok, new_tok)
                        changes_log.append(f"Link tương đối: {old_tok} -> {new_tok}")

                if old_rel_nodot != new_rel_nodot and ("/" in old_rel_nodot or file_orig_rel.endswith((".h", ".hpp", ".cpp", ".c"))):
                    old_tok2 = f"{q}{old_rel_nodot}{q}"
                    new_tok2 = f"{q}{new_rel_nodot}{q}"
                    if old_tok2 in updated:
                        updated = updated.replace(old_tok2, new_tok2)
                        changes_log.append(f"Include/Đường dẫn tương đối: {old_tok2} -> {new_tok2}")

        if orig_dir != new_dir:
            rel_link_pat = re.compile(r"""(['"`])(\.\.?/[a-zA-Z0-9_./\-]+)\1""")

            def _replace_outgoing_rel(match_obj):
                quote_ch = match_obj.group(1)
                rel_val = match_obj.group(2)
                resolved_old = normalize_rel_posix(posixpath.join(orig_dir if orig_dir else ".", rel_val))
                final_target = move_map.get(resolved_old, resolved_old)
                if final_target in all_project_files_set or final_target in move_map.values():
                    new_rel_val = self.compute_relative_link(file_new_rel, final_target, keep_dot_slash=True)
                    if new_rel_val != rel_val:
                        changes_log.append(f"Link nội bộ do đổi độ sâu thư mục: {quote_ch}{rel_val}{quote_ch} -> {quote_ch}{new_rel_val}{quote_ch}")
                        return f"{quote_ch}{new_rel_val}{quote_ch}"
                return match_obj.group(0)

            updated = rel_link_pat.sub(_replace_outgoing_rel, updated)

            if is_py and "os.path.abspath(__file__)" in updated:
                old_depth = 0 if not orig_dir else len(orig_dir.split("/"))
                new_depth = 0 if not new_dir else len(new_dir.split("/"))
                diff_depth = new_depth - old_depth
                if diff_depth > 0:
                    target_expr = "os.path.dirname(os.path.abspath(__file__))"
                    if target_expr in updated:
                        wrapped = target_expr
                        for _ in range(diff_depth):
                            wrapped = f"os.path.dirname({wrapped})"
                        updated = updated.replace(target_expr, wrapped)
                        changes_log.append(f"Cập nhật độ sâu BASE_DIR (__file__) thêm +{diff_depth} cấp thư mục cha")

        return updated, changes_log

    def analyze_relocation_plan(self, root_dir, map_text):
        move_map = self.parse_relocation_map_text(map_text)
        if not move_map:
            return None, "❌ Bản đồ di chuyển rỗng hoặc chưa đúng cú pháp `đường_dẫn_cũ -> đường_dẫn_mới`!"

        valid_moves = {}
        missing_files = []
        for old_rel, new_rel in move_map.items():
            full_old = os.path.join(root_dir, old_rel)
            if os.path.isfile(full_old):
                valid_moves[old_rel] = new_rel
            else:
                missing_files.append(old_rel)

        if not valid_moves:
            return None, f"❌ Không tìm thấy tệp nguồn nào trên ổ đĩa để di chuyển: {', '.join(missing_files)}"

        ignore_dirs = {".git", "__pycache__", "venv", ".venv", "build", "dist", ".idea", ".vscode", "node_modules", "bin", "obj"}
        all_files_map = {}
        for curr_root, dirs, files in os.walk(root_dir):
            dirs[:] = [d for d in sorted(dirs) if d not in ignore_dirs]
            for fn in sorted(files):
                if fn.endswith(".bak") or fn == os.path.basename(VAULT_FILE):
                    continue
                if fn.lower().endswith(SUPPORTED_CODE_EXTENSIONS):
                    full_p = os.path.join(curr_root, fn)
                    rel_p = normalize_rel_posix(os.path.relpath(full_p, root_dir))
                    try:
                        if os.path.getsize(full_p) <= 2 * 1024 * 1024:
                            all_files_map[rel_p] = read_text_file_safe(full_p)
                    except Exception:
                        pass

        all_files_set = set(all_files_map.keys())
        modified_contents = {}
        file_change_details = {}

        for rel_p, content in all_files_map.items():
            dest_rel = valid_moves.get(rel_p, rel_p)
            new_content, changes = self.rewrite_file_references_for_move_map(
                rel_p, dest_rel, content, valid_moves, all_files_set
            )
            if new_content != content or changes:
                modified_contents[rel_p] = new_content
                file_change_details[rel_p] = changes

        report_lines = [
            f"=== BÁO CÁO PHÂN TÍCH RÀNG BUỘC & ĐỊNH TUYẾN LINK TOÀN DỰ ÁN ===",
            f"• Tổng số tệp sẽ di chuyển sang vị trí mới : {len(valid_moves)} tệp",
            f"• Tổng số tệp trong dự án đã quét          : {len(all_files_map)} tệp",
            f"• Số tệp phát hiện có ràng buộc cần sửa    : {len(modified_contents)} tệp",
            ""
        ]
        if missing_files:
            report_lines.append(f"⚠️ Các tệp không tồn tại ở vị trí cũ (bỏ qua): {', '.join(missing_files)}\n")

        report_lines.append("[1. DANH SÁCH DI CHUYỂN TỆP]")
        for idx, (o_rel, n_rel) in enumerate(valid_moves.items(), 1):
            report_lines.append(f"  {idx}. {o_rel}  ==>  {n_rel}")

        report_lines.append("\n[2. CHI TIẾT CÁC TỆP CÓ RÀNG BUỘC LINK / IMPORT SẼ ĐƯỢC SỬA TỰ ĐỘNG]")
        if not file_change_details:
            report_lines.append("  ✔ Không có tệp nào bị đứt gãy liên kết. Có thể di chuyển ngay lập tức!")
        else:
            for idx, (f_rel, ch_list) in enumerate(file_change_details.items(), 1):
                dest_note = f" (Đồng thời chuyển sang `{valid_moves[f_rel]}`)" if f_rel in valid_moves else ""
                report_lines.append(f"  {idx}. 📄 {f_rel}{dest_note}:")
                for c_item in ch_list:
                    report_lines.append(f"      - {c_item}")

        plan_bundle = {
            "valid_moves": valid_moves,
            "all_files_before": all_files_map,
            "modified_contents": modified_contents,
            "file_change_details": file_change_details
        }
        return plan_bundle, "\n".join(report_lines)

    def execute_relocation_plan(self, root_dir, plan_bundle, vault_mgr):
        valid_moves = plan_bundle["valid_moves"]
        all_before = plan_bundle["all_files_before"]
        mod_contents = plan_bundle["modified_contents"]

        impacted_before = {}
        impacted_after = {}

        for rel_p in set(valid_moves.keys()) | set(mod_contents.keys()):
            if rel_p in all_before:
                impacted_before[rel_p] = all_before[rel_p]

        for rel_p, new_txt in mod_contents.items():
            if rel_p not in valid_moves:
                full_p = os.path.join(root_dir, rel_p)
                write_text_file_atomic(full_p, new_txt)
                impacted_after[rel_p] = new_txt

        created_init_dirs = []
        for old_rel, new_rel in valid_moves.items():
            final_txt = mod_contents.get(old_rel, all_before.get(old_rel, ""))
            old_full = os.path.join(root_dir, old_rel)
            new_full = os.path.join(root_dir, new_rel)
            os.makedirs(os.path.dirname(new_full), exist_ok=True)
            write_text_file_atomic(new_full, final_txt)
            impacted_after[new_rel] = final_txt

            if os.path.isfile(old_full) and os.path.abspath(old_full) != os.path.abspath(new_full):
                try:
                    os.remove(old_full)
                except Exception:
                    pass

            if new_rel.lower().endswith(".py") and "/" in new_rel:
                pkg_dir = os.path.dirname(new_full)
                init_py = os.path.join(pkg_dir, "__init__.py")
                if not os.path.exists(init_py):
                    write_text_file_atomic(init_py, "")
                    created_init_dirs.append(normalize_rel_posix(os.path.relpath(init_py, root_dir)))

        manifest_path = os.path.join(root_dir, LAYOUT_MAP_FILENAME)
        existing_map = {}
        if os.path.isfile(manifest_path):
            try:
                existing_map = json.loads(read_text_file_safe(manifest_path))
            except Exception:
                existing_map = {}
        existing_map.update(valid_moves)
        write_text_file_atomic(manifest_path, json.dumps(existing_map, indent=2, ensure_ascii=False))

        ses_id = vault_mgr.create_session_backup(
            root_dir,
            f"Relocate {len(valid_moves)} files & Rewrite {len(mod_contents)} files",
            list(impacted_after.keys()),
            impacted_before,
            impacted_after,
            is_full_manual=False
        )
        return ses_id, len(valid_moves), len(mod_contents), created_init_dirs

    def undo_last_relocation(self, root_dir, vault_mgr):
        manifest_path = os.path.join(root_dir, LAYOUT_MAP_FILENAME)
        if not os.path.isfile(manifest_path):
            return False, "Không tìm thấy hồ sơ di chuyển `.project_layout_map.json` trong dự án này."

        layout_map = json.loads(read_text_file_safe(manifest_path))
        norm_root = os.path.abspath(root_dir).replace("\\", "/")
        projects = vault_mgr.get_projects()
        sessions = projects.get(norm_root, {}).get("sessions", [])
        reloc_session = next((s for s in sessions if s.get("label", "").startswith("Relocate ")), None)

        restored_cnt = 0
        if reloc_session and reloc_session.get("files_before"):
            for orig_rel, orig_txt in reloc_session["files_before"].items():
                full_orig = os.path.join(root_dir, orig_rel)
                write_text_file_atomic(full_orig, orig_txt)
                restored_cnt += 1
            for _, moved_rel in layout_map.items():
                full_moved = os.path.join(root_dir, moved_rel)
                if os.path.isfile(full_moved):
                    try:
                        os.remove(full_moved)
                    except Exception:
                        pass
        else:
            for orig_rel, moved_rel in layout_map.items():
                full_moved = os.path.join(root_dir, moved_rel)
                full_orig = os.path.join(root_dir, orig_rel)
                if os.path.isfile(full_moved):
                    os.makedirs(os.path.dirname(full_orig), exist_ok=True)
                    shutil.move(full_moved, full_orig)
                    restored_cnt += 1

        try:
            os.remove(manifest_path)
        except Exception:
            pass
        return True, f"Đã hoàn tác vị trí và khôi phục nguyên trạng {restored_cnt} tệp!"


class ProjectTreeArchitect:
    def parse_ascii_tree(self, tree_text):
        lines = [ln.rstrip() for ln in tree_text.splitlines() if ln.strip()]
        parsed_items = []
        root_name = "NewProject"
        stack = []

        for line in lines:
            clean_line = re.split(r"\s+<--|\s+#\s+", line)[0].rstrip()
            if not clean_line:
                continue

            stripped_connectors = re.sub(r"^[│\s├└─\|\\\+\-📁📄]+", "", clean_line).strip()
            if not stripped_connectors:
                continue

            prefix_len = len(clean_line) - len(stripped_connectors)
            is_dir = stripped_connectors.endswith("/") or stripped_connectors.endswith("\\")
            name = stripped_connectors.strip("/\\")

            if not parsed_items and prefix_len == 0:
                root_name = name if name != "." else "ProjectRoot"
                stack = [(-1, root_name)]
                parsed_items.append(("DIR", root_name))
                continue

            while len(stack) > 1 and stack[-1][0] >= prefix_len:
                stack.pop()

            parent_path = stack[-1][1] if stack else root_name
            rel_path = f"{parent_path}/{name}" if parent_path else name

            if is_dir or ("." not in os.path.basename(name) and name.lower() not in ("dockerfile", "makefile", "procfile")):
                stack.append((prefix_len, rel_path))
                parsed_items.append(("DIR", rel_path))
            else:
                parsed_items.append(("FILE", rel_path))

        return root_name, parsed_items

    def build_project_on_disk(self, base_parent_dir, tree_text):
        root_name, items = self.parse_ascii_tree(tree_text)
        project_root = os.path.join(base_parent_dir, root_name)
        os.makedirs(project_root, exist_ok=True)

        created_dirs = []
        created_files = []

        for item_type, rel_p in items:
            parts = rel_p.split("/")
            sub_rel = "/".join(parts[1:]) if (parts[0] == root_name and len(parts) > 1) else ("" if parts[0] == root_name else rel_p)
            target_full = os.path.join(project_root, sub_rel) if sub_rel else project_root

            if item_type == "DIR":
                os.makedirs(target_full, exist_ok=True)
                if sub_rel:
                    created_dirs.append(sub_rel)
            else:
                os.makedirs(os.path.dirname(target_full), exist_ok=True)
                if not os.path.exists(target_full):
                    write_text_file_atomic(target_full, "{}\n" if target_full.endswith(".json") else "")
                created_files.append(sub_rel)

        return project_root, created_dirs, created_files


class BackupVaultManager:
    def __init__(self, vault_path=VAULT_FILE):
        self.vault_path = vault_path
        self.data = self.load_vault()

    def load_vault(self):
        if os.path.exists(self.vault_path):
            try:
                return json.loads(read_text_file_safe(self.vault_path))
            except Exception:
                return {"projects": {}}
        return {"projects": {}}

    def save_vault(self):
        try:
            write_text_file_atomic(self.vault_path, json.dumps(self.data, indent=2, ensure_ascii=False))
        except Exception:
            pass

    def get_vault_size_kb(self):
        if os.path.isfile(self.vault_path):
            try:
                return round(os.path.getsize(self.vault_path) / 1024.0, 1)
            except Exception:
                return 0.0
        return 0.0

    def scan_bak_files_in_project(self, root_dir):
        if not os.path.isdir(root_dir):
            return [], 0.0
        ignore_dirs = {".git", "venv", ".venv", "node_modules"}
        bak_list = []
        total_bytes = 0
        for curr_root, dirs, files in os.walk(root_dir):
            dirs[:] = [d for d in dirs if d not in ignore_dirs]
            for fn in files:
                if fn.endswith((".bak", ".tmp", ".pyc")) or ".tmp_" in fn:
                    full_p = os.path.join(curr_root, fn)
                    bak_list.append(full_p)
                    try:
                        total_bytes += os.path.getsize(full_p)
                    except Exception:
                        pass
        return bak_list, round(total_bytes / 1024.0, 1)

    def delete_all_bak_files(self, root_dir):
        bak_list, size_kb = self.scan_bak_files_in_project(root_dir)
        deleted_cnt = 0
        for bp in bak_list:
            try:
                os.remove(bp)
                deleted_cnt += 1
            except Exception:
                pass
        for curr_root, dirs, _ in os.walk(root_dir):
            for d in list(dirs):
                if d == "__pycache__":
                    shutil.rmtree(os.path.join(curr_root, d), ignore_errors=True)
        return deleted_cnt, size_kb

    def clear_project_sessions(self, proj_path=None):
        if proj_path is None:
            self.data = {"projects": {}}
        else:
            norm_p = os.path.abspath(proj_path).replace("\\", "/")
            if "projects" in self.data and norm_p in self.data["projects"]:
                del self.data["projects"][norm_p]
        self.save_vault()

    def collect_project_files(self, root_dir):
        ignore_dirs = {".git", "__pycache__", "venv", ".venv", "build", "dist", ".idea", ".vscode", "node_modules", "bin", "obj", "target"}
        snapshot = {}
        for curr_root, dirs, files in os.walk(root_dir):
            dirs[:] = [d for d in sorted(dirs) if d not in ignore_dirs]
            for fn in sorted(files):
                if fn.endswith(".bak"):
                    continue
                lower_fn = fn.lower()
                if (lower_fn.endswith(SUPPORTED_CODE_EXTENSIONS) or lower_fn in ("dockerfile", "makefile")) and fn != os.path.basename(self.vault_path):
                    full_p = os.path.join(curr_root, fn)
                    try:
                        if os.path.getsize(full_p) > 2 * 1024 * 1024:
                            continue
                        rel_p = os.path.relpath(full_p, root_dir).replace("\\", "/")
                        snapshot[rel_p] = read_text_file_safe(full_p)
                    except Exception:
                        pass
        return snapshot

    def create_session_backup(self, root_dir, label, patched_rel_files, files_before, files_after, is_full_manual=False):
        norm_root = os.path.abspath(root_dir).replace("\\", "/")
        if "projects" not in self.data:
            self.data["projects"] = {}
        if norm_root not in self.data["projects"]:
            self.data["projects"][norm_root] = {
                "project_name": os.path.basename(norm_root),
                "sessions": []
            }

        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        session_id = f"SES_{int(time.time())}"
        full_snap = self.collect_project_files(root_dir) if is_full_manual else {}

        session_entry = {
            "session_id": session_id,
            "timestamp": now_str,
            "label": label,
            "patched_files": list(patched_rel_files),
            "files_before": files_before,
            "files_after": files_after,
            "full_project_snapshot": full_snap
        }

        sessions = self.data["projects"][norm_root]["sessions"]
        sessions.insert(0, session_entry)
        self.data["projects"][norm_root]["sessions"] = sessions[:25]
        self.save_vault()
        return session_id

    def get_projects(self):
        return self.data.get("projects", {})


class ASTSmartPatcher:
    def sanitize_invisible_chars(self, text):
        if not text:
            return ""
        cleaned = text.replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "")
        return cleaned.replace("\r\n", "\n").replace("\r", "\n")

    def safe_resolve_target_path(self, root_dir, rel_file):
        root_abs = os.path.abspath(root_dir)
        clean_rel = normalize_rel_posix(rel_file)

        manifest_path = os.path.join(root_abs, LAYOUT_MAP_FILENAME)
        if os.path.isfile(manifest_path):
            try:
                layout_map = json.loads(read_text_file_safe(manifest_path))
                if clean_rel in layout_map:
                    mapped_rel = normalize_rel_posix(layout_map[clean_rel])
                    if os.path.exists(os.path.join(root_abs, mapped_rel)):
                        clean_rel = mapped_rel
            except Exception:
                pass

        target_abs = os.path.abspath(os.path.join(root_abs, clean_rel))
        if not os.path.exists(target_abs) and "/" not in clean_rel:
            for sub_f in ("ai_engine", "qa_testing", "tools", "modules", "core", "database"):
                candidate_abs = os.path.abspath(os.path.join(root_abs, sub_f, clean_rel))
                if os.path.isfile(candidate_abs):
                    target_abs = candidate_abs
                    break

        try:
            common = os.path.commonpath([root_abs, target_abs])
        except ValueError:
            raise ValueError(f"Đường dẫn '{rel_file}' nằm khác ổ đĩa với dự án!")
        if common != root_abs:
            raise ValueError(f"Từ chối đường dẫn không an toàn thoát khỏi thư mục gốc: '{rel_file}'")
        norm_rel = os.path.relpath(target_abs, root_abs).replace("\\", "/")
        return norm_rel, target_abs

    def strip_accidental_markdown_fences(self, code_str):
        cleaned = self.sanitize_invisible_chars(code_str)
        lines = cleaned.strip("\n").splitlines()
        if len(lines) >= 2 and lines[0].strip().startswith("```") and lines[-1].strip().startswith("```"):
            lines = lines[1:-1]
        return "\n".join(lines)

    def parse_patch_script_with_diagnostics(self, raw_text):
        clean_raw = self.sanitize_invisible_chars(raw_text)
        start_markers = list(re.finditer(r"===\s*PATCH_START\s*===", clean_raw))
        end_markers = list(re.finditer(r"===\s*PATCH_END\s*===", clean_raw))

        pattern = re.compile(
            r"===\s*PATCH_START\s*===\s*"
            r"(?:\*\*|#|\s)*TARGET_FILE(?:\*\*)*:\s*(?P<file>[^\n]+)\s*"
            r"(?:\*\*|#|\s)*ACTION(?:\*\*)*:\s*(?P<action>[^\n]+)\s*"
            r"(?:\*\*|#|\s)*TARGET_NAME(?:\*\*)*:\s*(?P<target>[^\n]+)\s*"
            r"<<<\s*CODE[^\n]*\n?(?P<code>.*?)>>>\s*END_CODE\s*"
            r"===\s*PATCH_END\s*===",
            re.DOTALL | re.IGNORECASE
        )

        patches = []
        matched_spans = []
        for match in pattern.finditer(clean_raw):
            cleaned_code = self.strip_accidental_markdown_fences(match.group("code"))
            start_line_in_raw = clean_raw[:match.start()].count("\n") + 1
            raw_file = match.group("file").strip().strip("`'\"*").replace("\\", "/").lstrip("/")
            raw_action = match.group("action").strip().strip("`'\"*").upper()
            raw_target = match.group("target").strip().strip("`'\"*")
            patches.append({
                "file": raw_file,
                "action": raw_action,
                "target": raw_target,
                "code": textwrap.dedent(cleaned_code).strip("\n"),
                "raw_line": start_line_in_raw
            })
            matched_spans.append((match.start(), match.end()))

        parse_warnings = []
        if len(start_markers) != len(end_markers):
            parse_warnings.append(
                f"⚠️ CẢNH BÁO CÚ PHÁP GÓI: Số lượng '=== PATCH_START ===' ({len(start_markers)}) không khớp với '=== PATCH_END ===' ({len(end_markers)})!"
            )

        if len(patches) < len(start_markers):
            for idx, sm in enumerate(start_markers, 1):
                s_pos = sm.start()
                if not any(ms <= s_pos < me for ms, me in matched_spans):
                    ln_num = clean_raw[:s_pos].count("\n") + 1
                    snippet = clean_raw[s_pos:s_pos + 220].replace("\n", " | ")
                    parse_warnings.append(
                        f"❌ KHỐI PATCH THỨ {idx} (Tại dòng {ln_num}) BỊ LỖI ĐỊNH DẠNG (Thiếu TARGET_FILE / ACTION / <<< CODE / >>> END_CODE): {snippet}..."
                    )

        return patches, parse_warnings

    def parse_patch_script(self, raw_text):
        patches, _ = self.parse_patch_script_with_diagnostics(raw_text)
        return patches

    def get_node_start_line(self, node):
        if hasattr(node, "decorator_list") and node.decorator_list:
            return min(d.lineno for d in node.decorator_list)
        return node.lineno

    def can_start_regex(self, prev_non_space_char, prev_word=""):
        if prev_word in ("return", "case", "throw", "delete", "void", "typeof", "instanceof", "in", "of", "yield", "await"):
            return True
        if not prev_non_space_char:
            return True
        return prev_non_space_char in ('(', ',', '=', ':', '[', '!', '&', '|', '?', '{', '}', ';', '+', '-', '*', '~', '^', '<', '>', '%')

    def format_line_excerpt(self, text, line_num):
        lines = text.splitlines()
        if 1 <= line_num <= len(lines):
            return f" [Dòng {line_num}: `{lines[line_num - 1].strip()[:80]}`]"
        return ""

    def scan_balanced_tokens(self, text, start_pos=0, stop_on_first_zero_brace=False, is_css=False, allow_regex=True):
        stack = []
        pairs = {')': '(', ']': '[', '}': '{'}
        template_expr_stack = []
        in_str = None
        is_csharp_verbatim = False
        cpp_raw_delim = None
        in_regex = False
        in_regex_char_class = False
        escaped = False
        in_line_comment = False
        in_block_comment = False
        prev_non_space = ''
        prev_word = ''
        curr_word_chars = []
        line_num = 1 + text[:start_pos].count('\n')
        i = start_pos
        n = len(text)

        while i < n:
            ch = text[i]
            nxt = text[i + 1] if i + 1 < n else ''

            if ch == '\n':
                line_num += 1
                in_line_comment = False
                if in_regex:
                    in_regex = False
                    in_regex_char_class = False
                if curr_word_chars:
                    prev_word = "".join(curr_word_chars)
                    curr_word_chars.clear()
                i += 1
                continue

            if in_line_comment:
                i += 1
                continue

            if in_block_comment:
                if ch == '*' and nxt == '/':
                    in_block_comment = False
                    i += 2
                else:
                    i += 1
                continue

            if cpp_raw_delim is not None:
                close_seq = f"){cpp_raw_delim}\""
                if text.startswith(close_seq, i):
                    i += len(close_seq)
                    cpp_raw_delim = None
                    prev_non_space = '"'
                else:
                    i += 1
                continue

            if in_str:
                if is_csharp_verbatim:
                    if ch == '"' and nxt == '"':
                        i += 2
                        continue
                    elif ch == '"':
                        in_str = None
                        is_csharp_verbatim = False
                        prev_non_space = '"'
                    i += 1
                    continue

                if escaped:
                    escaped = False
                    i += 1
                    continue
                if ch == '\\':
                    escaped = True
                    i += 1
                    continue
                if in_str == '`' and ch == '$' and nxt == '{':
                    template_expr_stack.append(len(stack))
                    stack.append(('{', line_num))
                    in_str = None
                    prev_non_space = '{'
                    i += 2
                    continue
                if ch == in_str:
                    in_str = None
                    prev_non_space = '"'
                i += 1
                continue

            if in_regex:
                if escaped:
                    escaped = False
                elif ch == '\\':
                    escaped = True
                elif ch == '[' and not in_regex_char_class:
                    in_regex_char_class = True
                elif ch == ']' and in_regex_char_class:
                    in_regex_char_class = False
                elif ch == '/' and not in_regex_char_class:
                    in_regex = False
                    prev_non_space = '/'
                i += 1
                continue

            if ch == '/' and nxt == '/':
                in_line_comment = True
                i += 2
                continue

            if ch == '/' and nxt == '*':
                in_block_comment = True
                i += 2
                continue

            if not is_css and ch == 'R' and nxt == '"':
                paren_pos = text.find('(', i + 2)
                if paren_pos != -1 and (paren_pos - (i + 2)) <= 16 and '\n' not in text[i + 2:paren_pos]:
                    cpp_raw_delim = text[i + 2:paren_pos]
                    i = paren_pos + 1
                    continue

            if not is_css and ch == '@' and nxt == '"':
                in_str = '"'
                is_csharp_verbatim = True
                i += 2
                continue

            if ch in ('"', "'", '`'):
                if curr_word_chars:
                    prev_word = "".join(curr_word_chars)
                    curr_word_chars.clear()
                in_str = ch
                is_csharp_verbatim = False
                i += 1
                continue

            if allow_regex and not is_css and ch == '/':
                if curr_word_chars:
                    prev_word = "".join(curr_word_chars)
                    curr_word_chars.clear()
                if self.can_start_regex(prev_non_space, prev_word):
                    in_regex = True
                    in_regex_char_class = False
                    i += 1
                    continue

            if ch.isalnum() or ch in ('_', '$'):
                curr_word_chars.append(ch)
            else:
                if curr_word_chars:
                    prev_word = "".join(curr_word_chars)
                    curr_word_chars.clear()

            if ch in ('(', '[', '{'):
                stack.append((ch, line_num))
                prev_non_space = ch
            elif ch in (')', ']', '}'):
                if not stack or stack[-1][0] != pairs[ch]:
                    excerpt = self.format_line_excerpt(text, line_num)
                    return False, -1, f"Lệch hoặc dư dấu đóng '{ch}' tại dòng {line_num}{excerpt}."
                stack.pop()
                prev_non_space = ch

                if ch == '}' and template_expr_stack and len(stack) == template_expr_stack[-1]:
                    template_expr_stack.pop()
                    in_str = '`'
                    i += 1
                    continue

                if stop_on_first_zero_brace and len(stack) == 0 and ch == '}':
                    end_pos = i + 1
                    while end_pos < n and text[end_pos] in (' ', '\t'):
                        end_pos += 1
                    if end_pos < n and text[end_pos] == ')':
                        end_pos += 1
                        while end_pos < n and text[end_pos] in (' ', '\t'):
                            end_pos += 1
                        if end_pos + 1 < n and text[end_pos:end_pos + 2] == '()':
                            end_pos += 2
                    if end_pos < n and text[end_pos] == ';':
                        end_pos += 1
                    return True, end_pos, "OK"
            elif not ch.isspace():
                prev_non_space = ch

            i += 1

        if stop_on_first_zero_brace:
            return False, -1, "Không tìm thấy dấu '}' đóng khối."

        if in_str:
            return False, -1, f"Chuỗi mở bằng dấu ({in_str}) chưa được đóng trước khi kết thúc đoạn code."

        if stack:
            last_ch, ln = stack[-1]
            excerpt = self.format_line_excerpt(text, ln)
            return False, -1, f"Thiếu dấu đóng cho ngoặc '{last_ch}' được mở tại dòng {ln}{excerpt}."

        return True, n, "OK"

    def validate_brace_language_balance(self, text, is_css=False, allow_regex=True):
        ok, _, msg = self.scan_balanced_tokens(text, 0, stop_on_first_zero_brace=False, is_css=is_css, allow_regex=allow_regex)
        return ok, msg

    def find_brace_block_end(self, text, open_brace_pos, is_css=False, allow_regex=True):
        ok, end_pos, _ = self.scan_balanced_tokens(text, open_brace_pos, stop_on_first_zero_brace=True, is_css=is_css, allow_regex=allow_regex)
        return end_pos if ok else -1

    def apply_snippet_patch(self, source_text, patch):
        raw_code = patch["code"]
        target = patch["target"]
        if "=== FIND ===" not in raw_code or "=== REPLACE ===" not in raw_code:
            return False, source_text, "ACTION: REPLACE_SNIPPET yêu cầu phải có '=== FIND ===' và '=== REPLACE ===' bên trong <<< CODE."

        blocks = re.split(r"===\s*FIND\s*===", raw_code)
        updated_text = source_text
        replaced_count = 0

        for idx, blk in enumerate(blocks[1:], 1):
            if "=== REPLACE ===" not in blk:
                return False, source_text, f"Khối FIND thứ {idx} thiếu thẻ '=== REPLACE ==='."
            find_part, rep_part = re.split(r"===\s*REPLACE\s*===", blk, maxsplit=1)
            find_str = find_part.strip("\n")
            rep_str = rep_part.strip("\n")
            if not find_str:
                return False, source_text, f"Khối FIND thứ {idx} bị rỗng."

            if find_str in updated_text:
                updated_text = updated_text.replace(find_str, rep_str, 1)
                replaced_count += 1
            else:
                src_lines = updated_text.splitlines()
                find_lines = [ln.strip() for ln in find_str.splitlines() if ln.strip()]
                matched_span = None
                if find_lines:
                    for i in range(len(src_lines) - len(find_lines) + 1):
                        window = [src_lines[i + k].strip() for k in range(len(find_lines))]
                        if window == find_lines:
                            matched_span = (i, i + len(find_lines))
                            break
                if matched_span:
                    s_ln, e_ln = matched_span
                    base_indent = re.match(r"^[ \t]*", src_lines[s_ln]).group(0)
                    indented_rep = textwrap.indent(textwrap.dedent(rep_str), base_indent).splitlines()
                    src_lines = src_lines[:s_ln] + indented_rep + src_lines[e_ln:]
                    updated_text = "\n".join(src_lines) + "\n"
                    replaced_count += 1
                else:
                    first_ln = find_str.splitlines()[0].strip()[:60]
                    return False, source_text, f"Không tìm thấy đoạn code cần sửa (Khối {idx}: `{first_ln}...`) trong '{target}'."

        return True, updated_text, f"Đã thay thế chính xác {replaced_count} đoạn code (REPLACE_SNIPPET) cho '{target}'."

    def apply_anchor_insert_patch(self, source_text, patch, insert_after=True):
        raw_code = patch["code"]
        target = patch["target"]
        if "=== ANCHOR ===" in raw_code and "=== INSERT ===" in raw_code:
            _, rest = re.split(r"===\s*ANCHOR\s*===", raw_code, maxsplit=1)
            anchor_part, insert_part = re.split(r"===\s*INSERT\s*===", rest, maxsplit=1)
            anchor_str = anchor_part.strip("\n")
            insert_str = insert_part.strip("\n")
        else:
            anchor_str = target
            insert_str = raw_code

        if not anchor_str:
            return False, source_text, "Thiếu mốc ANCHOR để chèn code."

        pos = source_text.find(anchor_str)
        if pos != -1:
            if insert_after:
                line_end = source_text.find("\n", pos + len(anchor_str))
                if line_end == -1:
                    updated = source_text + "\n" + insert_str + "\n"
                else:
                    updated = source_text[:line_end + 1] + insert_str + "\n" + source_text[line_end + 1:]
                return True, updated, f"Đã chèn code vào sau mốc '{anchor_str[:40]}'."
            else:
                line_start = source_text.rfind("\n", 0, pos) + 1
                updated = source_text[:line_start] + insert_str + "\n" + source_text[line_start:]
                return True, updated, f"Đã chèn code vào trước mốc '{anchor_str[:40]}'."

        return False, source_text, f"Không tìm thấy mốc ANCHOR `{anchor_str[:50]}` trong tệp."

    def find_js_or_clike_class_span(self, source_text, class_name, allow_regex=True):
        esc_cls = re.escape(class_name)
        pat = rf"(^[ \t]*(?:export\s+)?(?:default\s+)?(?:public\s+|private\s+|protected\s+|internal\s+|abstract\s+|sealed\s+|final\s+|static\s+)*(?:class|struct|interface)\s+{esc_cls}\b[^{{;]*\{{)"
        for m in re.finditer(pat, source_text, re.MULTILINE):
            s_idx = m.start(1)
            b_idx = source_text.find('{', s_idx)
            if b_idx != -1:
                e_idx = self.find_brace_block_end(source_text, b_idx, is_css=False, allow_regex=allow_regex)
                if e_idx != -1:
                    return s_idx, b_idx, e_idx
        return None

    def find_method_inside_class_body(self, source_text, class_brace_start, class_end, method_name, allow_regex=True):
        sub_text = source_text[class_brace_start + 1:class_end - 1]
        esc_m = re.escape(method_name)
        patterns = [
            rf"(^[ \t]*(?:public|private|protected|internal|static|virtual|override|async|inline|constexpr|explicit|friend|final|synchronized|\s)*[a-zA-Z0-9_<>\[\]:,\*\s&~?]+\b{esc_m}\s*\([^;{{}}]*\)\s*(?:const\s*)?(?:noexcept\s*)?(?:override\s*)?(?::\s*[^{{]+)?\{{)",
            rf"(^[ \t]*(?:public\s+|private\s+|protected\s+|async\s+|static\s+|get\s+|set\s+)*{esc_m}\s*\([^;{{}}]*\)\s*(?::\s*[^{{]+)?\{{)"
        ]
        for pat in patterns:
            for m in re.finditer(pat, sub_text, re.MULTILINE):
                rel_start = m.start(1)
                abs_start = class_brace_start + 1 + rel_start
                abs_brace = source_text.find('{', abs_start)
                if abs_brace != -1 and abs_brace < class_end:
                    abs_end = self.find_brace_block_end(source_text, abs_brace, is_css=False, allow_regex=allow_regex)
                    if abs_end != -1 and abs_end <= class_end:
                        return abs_start, abs_end
        return None

    def find_js_target_span(self, source_text, target_name):
        if "." in target_name or "::" in target_name:
            sep = "::" if "::" in target_name else "."
            cls_name, meth_name = target_name.split(sep, 1)
            cls_span = self.find_js_or_clike_class_span(source_text, cls_name, allow_regex=True)
            if cls_span:
                _, b_idx, e_idx = cls_span
                m_span = self.find_method_inside_class_body(source_text, b_idx, e_idx, meth_name, allow_regex=True)
                if m_span:
                    return m_span

        escaped_t = re.escape(target_name)
        patterns = [
            rf"(^[ \t]*\(\s*(?:async\s+)?function\s+{escaped_t}\s*\([^)]*\)\s*\{{)",
            rf"(^[ \t]*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+{escaped_t}\s*(?:<[^>]+>)?\s*\([^)]*\)\s*(?::\s*[^{{]+)?\{{)",
            rf"(^[ \t]*(?:export\s+)?(?:const|let|var)\s+{escaped_t}\s*(?::\s*[^=]+)?=\s*(?:async\s*)?(?:function\s*\([^)]*\)|\([^)]*\)\s*(?::\s*[^=>]+)?=>|[^={{;]+\s*=>)\s*\{{)",
            rf"(^[ \t]*(?:export\s+)?(?:const|let|var)\s+{escaped_t}\s*(?::\s*[^=]+)?=\s*\{{)",
            rf"(^[ \t]*window\.{escaped_t}\s*=\s*(?:async\s*)?function\s*\([^)]*\)\s*\{{)",
            rf"(^[ \t]*window\.{escaped_t}\s*=\s*\{{)",
            rf"(^[ \t]*(?:export\s+)?(?:default\s+)?class\s+{escaped_t}(?:\s+extends\s+[^\s{{]+)?(?:\s+implements\s+[^{{]+)?\s*\{{)"
        ]
        for pat in patterns:
            for m in re.finditer(pat, source_text, re.MULTILINE):
                start_idx = m.start(1)
                open_ch_pos = source_text.find('{', start_idx)
                if open_ch_pos != -1:
                    end_idx = self.find_brace_block_end(source_text, open_ch_pos, is_css=False, allow_regex=True)
                    if end_idx != -1:
                        return start_idx, end_idx

        arr_pat = rf"(^[ \t]*(?:export\s+)?(?:const|let|var)\s+{escaped_t}\s*(?::\s*[^=]+)?=\s*\[)"
        m_arr = re.search(arr_pat, source_text, re.MULTILINE)
        if m_arr:
            s_idx = m_arr.start(1)
            b_idx = source_text.find('[', s_idx)
            semi_pos = source_text.find('];', b_idx)
            if semi_pos != -1:
                return s_idx, semi_pos + 2

        assign_pat = rf"(^[ \t]*(?:const|let|var|window\.)\s*{escaped_t}\s*=\s*[^;\r\n]+;)"
        m_simple = re.search(assign_pat, source_text, re.MULTILINE)
        if m_simple:
            return m_simple.start(1), m_simple.end(1)

        return None

    def find_clike_target_span(self, source_text, target_name):
        if "::" in target_name or "." in target_name:
            sep = "::" if "::" in target_name else "."
            cls_name, meth_name = target_name.split(sep, 1)
            esc_cpp = re.escape(f"{cls_name}::{meth_name}")
            cpp_pat = rf"(^[ \t]*(?:[a-zA-Z0-9_<>\[\]:,\*\s&~]+)?\b{esc_cpp}\s*\([^;{{}}]*\)\s*(?:const\s*)?(?:noexcept\s*)?(?::\s*[^{{]+)?\{{)"
            m_cpp = re.search(cpp_pat, source_text, re.MULTILINE)
            if m_cpp:
                s_idx = m_cpp.start(1)
                b_idx = source_text.find('{', s_idx)
                if b_idx != -1:
                    e_idx = self.find_brace_block_end(source_text, b_idx, is_css=False, allow_regex=False)
                    if e_idx != -1:
                        return s_idx, e_idx

            cls_span = self.find_js_or_clike_class_span(source_text, cls_name, allow_regex=False)
            if cls_span:
                _, b_idx, e_idx = cls_span
                m_span = self.find_method_inside_class_body(source_text, b_idx, e_idx, meth_name, allow_regex=False)
                if m_span:
                    return m_span

        cls_span = self.find_js_or_clike_class_span(source_text, target_name, allow_regex=False)
        if cls_span:
            return cls_span[0], cls_span[2]

        esc_t = re.escape(target_name)
        fn_pat = rf"(^[ \t]*(?:public|private|protected|internal|static|virtual|override|async|inline|constexpr|explicit|func|fn|\s)*[a-zA-Z0-9_<>\[\]:,\*\s&~?]+\b{esc_t}\s*\([^;{{}}]*\)\s*(?:->\s*[^{{]+)?(?:const\s*)?(?:noexcept\s*)?\{{)"
        for m in re.finditer(fn_pat, source_text, re.MULTILINE):
            s_idx = m.start(1)
            b_idx = source_text.find('{', s_idx)
            if b_idx != -1:
                e_idx = self.find_brace_block_end(source_text, b_idx, is_css=False, allow_regex=False)
                if e_idx != -1:
                    return s_idx, e_idx

        return None

    def apply_clike_smart_patch(self, source_text, patch):
        action = patch["action"]
        target = patch["target"]
        new_code = patch["code"]

        ok_bal, bal_msg = self.validate_brace_language_balance(new_code, is_css=False, allow_regex=False)
        if not ok_bal:
            return False, source_text, f"Code C/C++/C#/Java/Go/Rust mới bị lỗi ngoặc: {bal_msg}"

        if action == "REPLACE_FILE" or target == "ALL" or not source_text.strip():
            return True, new_code + "\n", "Đã ghi đè toàn bộ tệp."

        if action == "ADD_IMPORT":
            existing_lines = source_text.splitlines()
            new_includes = [ln for ln in new_code.splitlines() if ln.strip() and ln.strip() not in source_text]
            if not new_includes:
                return True, source_text, "#include / using / import đã tồn tại."
            insert_idx = 0
            for idx, ln in enumerate(existing_lines):
                if ln.strip().startswith(("#include", "#pragma", "using ", "package ", "import ", "use ")):
                    insert_idx = idx + 1
            updated = "\n".join(existing_lines[:insert_idx] + new_includes + existing_lines[insert_idx:]) + "\n"
            return True, updated, f"Đã thêm {len(new_includes)} dòng khai báo thư viện."

        span = self.find_clike_target_span(source_text, target)
        if action == "DELETE_TARGET":
            if not span:
                return False, source_text, f"Không tìm thấy '{target}' để xóa."
            s_idx, e_idx = span
            return True, source_text[:s_idx] + source_text[e_idx:], f"Đã xóa '{target}'."

        if span is not None:
            s_idx, e_idx = span
            line_start = source_text.rfind('\n', 0, s_idx) + 1
            indent_prefix = source_text[line_start:s_idx]
            if indent_prefix.strip():
                indent_prefix = ""
            indented_new = textwrap.indent(new_code, indent_prefix) if indent_prefix else new_code
            updated_src = source_text[:line_start] + indented_new + source_text[e_idx:]
            ok_total, total_msg = self.validate_brace_language_balance(updated_src, is_css=False, allow_regex=False)
            if not ok_total:
                return False, source_text, f"Sau khi ghép '{target}' bị lệch ngoặc: {total_msg}"
            return True, updated_src, f"Đã cập nhật hàm/class/method '{target}'."

        if action == "REPLACE_METHOD" and ("." in target or "::" in target):
            sep = "::" if "::" in target else "."
            cls_name, meth_name = target.split(sep, 1)
            cls_span = self.find_js_or_clike_class_span(source_text, cls_name, allow_regex=False)
            if cls_span:
                _, _, cls_end = cls_span
                close_brace_pos = source_text.rfind('}', 0, cls_end)
                if close_brace_pos != -1:
                    indented_new = textwrap.indent(new_code, "    ")
                    updated_src = source_text[:close_brace_pos] + "\n" + indented_new + "\n" + source_text[close_brace_pos:]
                    return True, updated_src, f"Đã thêm mới method '{meth_name}' vào trong class '{cls_name}'."

        updated_src = source_text.rstrip() + "\n\n" + new_code + "\n"
        return True, updated_src, f"Đã nối thêm khối '{target}' vào cuối tệp."

    def apply_js_smart_patch(self, source_text, patch):
        action = patch["action"]
        target = patch["target"]
        new_code = patch["code"]

        ok_bal, bal_msg = self.validate_brace_language_balance(new_code, is_css=False, allow_regex=True)
        if not ok_bal:
            return False, source_text, f"Code JS/TS mới bị lỗi cấu trúc ngoặc: {bal_msg}"

        if action == "REPLACE_FILE" or target == "ALL" or not source_text.strip():
            return True, new_code + "\n", "Đã ghi đè toàn bộ tệp JavaScript/TypeScript."

        if action == "ADD_IMPORT":
            existing_lines = source_text.splitlines()
            new_imports = [ln for ln in new_code.splitlines() if ln.strip() and ln.strip() not in source_text]
            if not new_imports:
                return True, source_text, "Import JS/TS đã tồn tại."
            insert_idx = 0
            for idx, ln in enumerate(existing_lines):
                if ln.strip().startswith(("import ", "const ", "require(")):
                    insert_idx = idx + 1
                elif insert_idx > 0:
                    break
            updated = "\n".join(existing_lines[:insert_idx] + new_imports + existing_lines[insert_idx:]) + "\n"
            return True, updated, f"Đã thêm {len(new_imports)} dòng import JS/TS."

        span = self.find_js_target_span(source_text, target)
        if action == "DELETE_TARGET":
            if not span:
                return False, source_text, f"Không tìm thấy '{target}' để xóa."
            s_idx, e_idx = span
            return True, source_text[:s_idx] + source_text[e_idx:], f"Đã xóa '{target}'."

        if span is not None:
            s_idx, e_idx = span
            line_start = source_text.rfind('\n', 0, s_idx) + 1
            indent_prefix = source_text[line_start:s_idx]
            if indent_prefix.strip():
                indent_prefix = ""
            indented_new = textwrap.indent(new_code, indent_prefix) if indent_prefix else new_code
            updated_src = source_text[:line_start] + indented_new + source_text[e_idx:]
            ok_total, total_msg = self.validate_brace_language_balance(updated_src, is_css=False, allow_regex=True)
            if not ok_total:
                return False, source_text, f"Sau khi ghép '{target}' vào JS bị lệch ngoặc: {total_msg}"
            return True, updated_src, f"Đã cập nhật hàm/method/khối JS '{target}'."

        if action == "REPLACE_METHOD" and "." in target:
            cls_name, meth_name = target.split(".", 1)
            cls_span = self.find_js_or_clike_class_span(source_text, cls_name, allow_regex=True)
            if cls_span:
                _, _, cls_end = cls_span
                close_brace_pos = source_text.rfind('}', 0, cls_end)
                if close_brace_pos != -1:
                    indented_new = textwrap.indent(new_code, "        ")
                    updated_src = source_text[:close_brace_pos] + "\n" + indented_new + "\n    " + source_text[close_brace_pos:]
                    return True, updated_src, f"Đã thêm mới method '{meth_name}' vào class JS '{cls_name}'."

        iife_end = re.search(r"\}\)\(\);\s*$", source_text)
        if iife_end:
            insert_pos = iife_end.start()
            indented_new = textwrap.indent(new_code, "    ")
            updated_src = source_text[:insert_pos] + "\n" + indented_new + "\n" + source_text[insert_pos:]
            return True, updated_src, f"Đã chèn thêm khối JS mới '{target}' vào trước cuối IIFE."
        else:
            updated_src = source_text.rstrip() + "\n\n" + new_code + "\n"
            return True, updated_src, f"Đã nối thêm khối JS mới '{target}' vào cuối tệp."

    def apply_css_smart_patch(self, source_text, patch):
        action = patch["action"]
        target = patch["target"]
        new_code = patch["code"]

        ok_bal, bal_msg = self.validate_brace_language_balance(new_code, is_css=True, allow_regex=False)
        if not ok_bal:
            return False, source_text, f"Code CSS mới bị lỗi ngoặc: {bal_msg}"

        if action == "REPLACE_FILE" or target == "ALL" or not source_text.strip():
            return True, new_code + "\n", "Đã ghi đè toàn bộ tệp CSS."

        esc_target = re.escape(target)
        pat = rf"(^[ \t]*{esc_target}(?:[ \t,>+\~:{{][^{{]*)?\{{)"
        m = re.search(pat, source_text, re.MULTILINE)
        if m:
            s_idx = m.start(1)
            brace_idx = source_text.find('{', s_idx)
            e_idx = self.find_brace_block_end(source_text, brace_idx, is_css=True, allow_regex=False)
            if e_idx != -1:
                updated = source_text[:s_idx] + ("" if action == "DELETE_TARGET" else new_code) + source_text[e_idx:]
                return True, updated, f"Đã cập nhật selector CSS '{target}'."

        updated = source_text.rstrip() + "\n\n" + new_code + "\n"
        return True, updated, f"Đã thêm mới selector CSS '{target}' vào cuối tệp."

    def apply_html_smart_patch(self, source_text, patch):
        action = patch["action"]
        target = patch["target"]
        new_code = patch["code"]

        if action == "REPLACE_FILE" or target == "ALL" or not source_text.strip():
            return True, new_code + "\n", "Đã ghi đè toàn bộ tệp HTML."

        attr_chunk = r'(?:[^>"\']|"[^"]*"|\'[^\']*\')*'
        if target.startswith("<") and target.endswith(">"):
            t_name = target.strip("<> ").split()[0]
            open_pat = re.compile(rf"<({re.escape(t_name)})\b{attr_chunk}>", re.IGNORECASE)
        elif target.startswith("."):
            cls_name = target.lstrip(".")
            open_pat = re.compile(rf"<([a-zA-Z0-9\-]+)\b{attr_chunk}\bclass\s*=\s*['\"][^'\"]*\b{re.escape(cls_name)}\b[^'\"]*['\"]{attr_chunk}>", re.IGNORECASE)
        else:
            id_clean = target.lstrip('#')
            open_pat = re.compile(rf"<([a-zA-Z0-9\-]+)\b{attr_chunk}\bid\s*=\s*['\"]{re.escape(id_clean)}['\"]{attr_chunk}>", re.IGNORECASE)

        m = open_pat.search(source_text)
        if not m:
            return False, source_text, f"Không tìm thấy thẻ HTML nào khớp với '{target}'."

        tag_name = m.group(1).lower()
        start_idx = m.start()
        void_tags = {"input", "img", "br", "hr", "meta", "link", "source", "area", "base", "col", "embed", "param", "track", "wbr"}
        if tag_name in void_tags or m.group(0).endswith("/>"):
            end_idx = m.end()
            updated = source_text[:start_idx] + ("" if action == "DELETE_TARGET" else new_code) + source_text[end_idx:]
            return True, updated, f"Đã cập nhật thẻ đơn HTML <{tag_name}> ({target})."

        tag_iter = re.compile(rf"<(/?){re.escape(tag_name)}\b{attr_chunk}>", re.IGNORECASE)
        depth = 0
        for tm in tag_iter.finditer(source_text, start_idx):
            is_close = (tm.group(1) == '/')
            full_tag = tm.group(0)
            self_closing = full_tag.endswith('/>')
            if not is_close and not self_closing:
                depth += 1
            elif is_close:
                depth -= 1
                if depth == 0:
                    end_idx = tm.end()
                    updated = source_text[:start_idx] + ("" if action == "DELETE_TARGET" else new_code) + source_text[end_idx:]
                    return True, updated, f"Đã cập nhật thẻ HTML <{tag_name}> ({target})."

        return False, source_text, f"Không tìm được thẻ đóng </{tag_name}> cho '{target}'."

    def apply_sfc_vue_svelte_patch(self, source_text, patch):
        action = patch["action"]
        target = patch["target"]
        if action == "REPLACE_FILE" or target == "ALL" or not source_text.strip():
            return True, patch["code"] + "\n", "Đã ghi đè toàn bộ tệp Component (.vue/.svelte)."
        if action == "REPLACE_TAG" or target.startswith(("#", ".", "<")):
            return self.apply_html_smart_patch(source_text, patch)

        script_m = re.search(r"(<script\b[^>]*>)(.*?)(</script>)", source_text, re.DOTALL | re.IGNORECASE)
        if script_m:
            s_open, s_body, s_close = script_m.group(1), script_m.group(2), script_m.group(3)
            ok, new_body, msg = self.apply_js_smart_patch(s_body, patch)
            if ok:
                updated = source_text[:script_m.start()] + s_open + "\n" + new_body.strip("\n") + "\n" + s_close + source_text[script_m.end():]
                return True, updated, f"[SFC <script>] {msg}"

        style_m = re.search(r"(<style\b[^>]*>)(.*?)(</style>)", source_text, re.DOTALL | re.IGNORECASE)
        if style_m and action == "REPLACE_CLASS":
            st_open, st_body, st_close = style_m.group(1), style_m.group(2), style_m.group(3)
            ok, new_body, msg = self.apply_css_smart_patch(st_body, patch)
            if ok:
                updated = source_text[:style_m.start()] + st_open + "\n" + new_body.strip("\n") + "\n" + st_close + source_text[style_m.end():]
                return True, updated, f"[SFC <style>] {msg}"

        return self.apply_html_smart_patch(source_text, patch)

    def apply_sql_smart_patch(self, source_text, patch):
        action = patch["action"]
        target = patch["target"]
        new_code = patch["code"]
        if action == "REPLACE_FILE" or target == "ALL" or not source_text.strip():
            return True, new_code + "\n", "Đã ghi đè toàn bộ tệp SQL."

        esc_t = re.escape(target)
        pat = re.compile(
            rf"(^[ \t]*CREATE\s+(?:OR\s+REPLACE\s+)?(?:TABLE|VIEW|FUNCTION|PROCEDURE|TRIGGER)\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"'\[]?{esc_t}[`\"'\]]?\b.*?;)",
            re.MULTILINE | re.DOTALL | re.IGNORECASE
        )
        m = pat.search(source_text)
        if m:
            s_idx, e_idx = m.start(1), m.end(1)
            updated = source_text[:s_idx] + ("" if action == "DELETE_TARGET" else new_code) + source_text[e_idx:]
            return True, updated, f"Đã cập nhật đối tượng SQL '{target}'."

        updated = source_text.rstrip() + "\n\n" + new_code + "\n"
        return True, updated, f"Đã nối thêm câu lệnh SQL '{target}' vào cuối tệp."

    def apply_single_patch_to_source(self, source_text, patch):
        source_text = self.sanitize_invisible_chars(source_text)
        rel_file = patch["file"].lower()
        action = patch["action"]
        target = patch["target"]
        new_code = patch["code"]

        if "NIVIDA-CAT-SHIELD-OBFUSCATED" in source_text[:350] and action != "REPLACE_FILE":
            return (
                False,
                source_text,
                "Tệp này đang ở trạng thái khóa bảo mật bởi 'cat_code_obfuscator.py'! Vui lòng bấm [🔓 CHIỀU 2: GỠ RỐI] trước khi vá một phần, hoặc dùng ACTION: REPLACE_FILE."
            )

        if action == "REPLACE_SNIPPET":
            return self.apply_snippet_patch(source_text, patch)
        if action == "INSERT_AFTER":
            return self.apply_anchor_insert_patch(source_text, patch, insert_after=True)
        if action == "INSERT_BEFORE":
            return self.apply_anchor_insert_patch(source_text, patch, insert_after=False)

        if rel_file.endswith((".vue", ".svelte", ".astro")):
            return self.apply_sfc_vue_svelte_patch(source_text, patch)
        if rel_file.endswith((".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx")):
            return self.apply_js_smart_patch(source_text, patch)
        if rel_file.endswith((".css", ".scss", ".less")):
            return self.apply_css_smart_patch(source_text, patch)
        if rel_file.endswith((".html", ".htm")):
            return self.apply_html_smart_patch(source_text, patch)
        if rel_file.endswith(".sql"):
            return self.apply_sql_smart_patch(source_text, patch)
        if rel_file.endswith((".c", ".cpp", ".cc", ".cxx", ".h", ".hpp", ".ino", ".cs", ".java", ".kt", ".swift", ".go", ".rs", ".php", ".dart")):
            return self.apply_clike_smart_patch(source_text, patch)

        is_python = rel_file.endswith((".py", ".pyw"))

        if action == "REPLACE_FILE":
            if is_python and new_code.strip():
                try:
                    ast.parse(new_code)
                except SyntaxError as e:
                    excerpt = self.format_line_excerpt(new_code, e.lineno or 1)
                    return False, source_text, f"Code Python bị lỗi cú pháp tại dòng {e.lineno}: {e.msg}{excerpt}"
            elif rel_file.endswith(".json") and new_code.strip():
                try:
                    json.loads(new_code)
                except Exception as e:
                    return False, source_text, f"Nội dung JSON không hợp lệ: {e}"
            return True, new_code + "\n", "Ghi đè toàn bộ tệp thành công."

        if not is_python:
            return True, new_code + "\n", "Đã cập nhật nội dung tệp cấu hình."

        if action != "DELETE_TARGET":
            try:
                parsed_new = ast.parse(new_code)
            except SyntaxError as e:
                excerpt = self.format_line_excerpt(new_code, e.lineno or 1)
                return False, source_text, f"Code trong gói update bị lỗi cú pháp Python tại dòng {e.lineno}: {e.msg}{excerpt}"
        else:
            parsed_new = None

        try:
            tree = ast.parse(source_text) if source_text.strip() else ast.parse("")
        except SyntaxError as e:
            excerpt = self.format_line_excerpt(source_text, e.lineno or 1)
            return False, source_text, f"Tệp gốc đang bị lỗi cú pháp tại dòng {e.lineno}: {e.msg}{excerpt}"

        lines = source_text.splitlines()

        if action == "ADD_IMPORT":
            existing_text = "\n".join(lines)
            new_import_lines = [ln for ln in new_code.splitlines() if ln.strip() and ln.strip() not in existing_text]
            if not new_import_lines:
                return True, source_text, "Import đã tồn tại, bỏ qua."
            insert_idx = 0
            for node in tree.body:
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    insert_idx = max(insert_idx, node.end_lineno)
            updated_lines = lines[:insert_idx] + new_import_lines + lines[insert_idx:]
            res_text = "\n".join(updated_lines) + "\n"
            ast.parse(res_text)
            return True, res_text, f"Đã thêm {len(new_import_lines)} dòng import."

        if action == "DELETE_TARGET":
            if "." in target:
                cls_name, meth_name = target.split(".", 1)
                for node in tree.body:
                    if isinstance(node, ast.ClassDef) and node.name == cls_name:
                        for sub in node.body:
                            if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)) and sub.name == meth_name:
                                s_ln = self.get_node_start_line(sub) - 1
                                e_ln = sub.end_lineno
                                updated_lines = lines[:s_ln] + lines[e_ln:]
                                return True, "\n".join(updated_lines) + "\n", f"Đã xóa method '{target}'."
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == target:
                    s_ln = self.get_node_start_line(node) - 1
                    e_ln = node.end_lineno
                    updated_lines = lines[:s_ln] + lines[e_ln:]
                    return True, "\n".join(updated_lines) + "\n", f"Đã xóa '{target}' (dòng {s_ln + 1}-{e_ln})."
            return False, source_text, f"Không tìm thấy '{target}' để xóa."

        if action == "REPLACE_CLASS":
            target_node = None
            for node in tree.body:
                if isinstance(node, ast.ClassDef) and node.name == target:
                    target_node = node
                    break
            new_block_lines = new_code.splitlines()
            if target_node is not None:
                start_ln = self.get_node_start_line(target_node) - 1
                end_ln = target_node.end_lineno
                updated_lines = lines[:start_ln] + new_block_lines + lines[end_ln:]
                msg = f"Đã ghi đè class '{target}' (dòng {start_ln + 1}-{end_ln})."
            else:
                insert_pos = len(lines)
                for node in tree.body:
                    try:
                        if isinstance(node, ast.If) and "__main__" in ast.unparse(node.test):
                            insert_pos = self.get_node_start_line(node) - 1
                            break
                    except Exception:
                        pass
                updated_lines = lines[:insert_pos] + ["", ""] + new_block_lines + [""] + lines[insert_pos:]
                msg = f"Đã thêm mới class '{target}'."
            res_text = "\n".join(updated_lines) + "\n"
            ast.parse(res_text)
            return True, res_text, msg

        if action == "REPLACE_FUNC":
            if "." in target:
                patch_copy = dict(patch)
                patch_copy["action"] = "REPLACE_METHOD"
                return self.apply_single_patch_to_source(source_text, patch_copy)

            target_node = None
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == target:
                    target_node = node
                    break
                if isinstance(node, ast.Assign):
                    for t in node.targets:
                        if isinstance(t, ast.Name) and t.id == target:
                            target_node = node
                            break
            new_block_lines = new_code.splitlines()
            if target_node is not None:
                start_ln = self.get_node_start_line(target_node) - 1
                end_ln = target_node.end_lineno
                updated_lines = lines[:start_ln] + new_block_lines + lines[end_ln:]
                msg = f"Đã ghi đè hàm/biến '{target}' (dòng {start_ln + 1}-{end_ln})."
            else:
                insert_pos = len(lines)
                for node in tree.body:
                    try:
                        if isinstance(node, ast.If) and "__main__" in ast.unparse(node.test):
                            insert_pos = self.get_node_start_line(node) - 1
                            break
                    except Exception:
                        pass
                updated_lines = lines[:insert_pos] + ["", ""] + new_block_lines + [""] + lines[insert_pos:]
                msg = f"Đã thêm mới hàm/biến '{target}' vào cuối tệp an toàn."
            res_text = "\n".join(updated_lines) + "\n"
            ast.parse(res_text)
            return True, res_text, msg

        if action == "REPLACE_METHOD":
            if "." not in target:
                patch_copy = dict(patch)
                patch_copy["action"] = "REPLACE_FUNC"
                return self.apply_single_patch_to_source(source_text, patch_copy)

            cls_name, meth_name = target.split(".", 1)
            if parsed_new and len(parsed_new.body) == 1 and isinstance(parsed_new.body[0], ast.ClassDef) and parsed_new.body[0].name == cls_name:
                for sub_n in parsed_new.body[0].body:
                    if isinstance(sub_n, (ast.FunctionDef, ast.AsyncFunctionDef)) and sub_n.name == meth_name:
                        s_l = self.get_node_start_line(sub_n) - 1
                        e_l = sub_n.end_lineno
                        new_code = textwrap.dedent("\n".join(new_code.splitlines()[s_l:e_l]))
                        break

            class_node = None
            for node in tree.body:
                if isinstance(node, ast.ClassDef) and node.name == cls_name:
                    class_node = node
                    break
            if class_node is None:
                return False, source_text, f"Không tìm thấy class '{cls_name}' trong tệp."

            indent_spaces = " " * (class_node.col_offset + 4)
            indented_code = textwrap.indent(textwrap.dedent(new_code), indent_spaces)
            new_meth_lines = indented_code.splitlines()

            meth_node = None
            for item in class_node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == meth_name:
                    meth_node = item
                    break

            if meth_node is not None:
                start_ln = self.get_node_start_line(meth_node) - 1
                end_ln = meth_node.end_lineno
                updated_lines = lines[:start_ln] + new_meth_lines + lines[end_ln:]
                msg = f"Đã ghi đè method '{cls_name}.{meth_name}' (dòng {start_ln + 1}-{end_ln})."
            else:
                end_ln = class_node.end_lineno
                updated_lines = lines[:end_ln] + [""] + new_meth_lines + lines[end_ln:]
                msg = f"Đã thêm mới method '{cls_name}.{meth_name}' vào cuối class '{cls_name}'."

            res_text = "\n".join(updated_lines) + "\n"
            try:
                ast.parse(res_text)
            except SyntaxError as e:
                excerpt = self.format_line_excerpt(res_text, e.lineno or 1)
                return False, source_text, f"Sau khi ghép method '{target}' phát sinh lỗi cú pháp tại dòng {e.lineno}: {e.msg}{excerpt}"
            return True, res_text, msg

        return False, source_text, f"Không hỗ trợ loại ACTION '{action}'."

    def audit_entire_project_health(self, root_dir):
        ignore_dirs = {".git", "__pycache__", "venv", ".venv", "build", "dist", ".idea", ".vscode", "node_modules", "bin", "obj", "target"}
        checked_cnt = 0
        errors = []
        obfuscated_list = []

        for curr_root, dirs, files in os.walk(root_dir):
            dirs[:] = [d for d in sorted(dirs) if d not in ignore_dirs]
            for fn in sorted(files):
                if fn.endswith(".bak"):
                    continue
                full_p = os.path.join(curr_root, fn)
                rel_p = os.path.relpath(full_p, root_dir).replace("\\", "/")
                lower_fn = fn.lower()
                if not lower_fn.endswith((".py", ".js", ".ts", ".css", ".json", ".cpp", ".h", ".cs")):
                    continue
                try:
                    src = read_text_file_safe(full_p)
                except Exception as e:
                    errors.append(f"❌ [{rel_p}] Lỗi đọc tệp: {e}")
                    continue

                checked_cnt += 1
                if "NIVIDA-CAT-SHIELD-OBFUSCATED" in src[:350]:
                    obfuscated_list.append(rel_p)

                if lower_fn.endswith(".py") and src.strip():
                    try:
                        ast.parse(src)
                    except SyntaxError as e:
                        excerpt = self.format_line_excerpt(src, e.lineno or 1)
                        errors.append(f"❌ [PYTHON SYNTAX] {rel_p} (Dòng {e.lineno}): {e.msg}{excerpt}")
                elif lower_fn.endswith((".js", ".ts")) and src.strip():
                    ok, msg = self.validate_brace_language_balance(src, is_css=False, allow_regex=True)
                    if not ok:
                        errors.append(f"❌ [JS/TS BRACE] {rel_p}: {msg}")
                elif lower_fn.endswith(".css") and src.strip():
                    ok, msg = self.validate_brace_language_balance(src, is_css=True, allow_regex=False)
                    if not ok:
                        errors.append(f"❌ [CSS BRACE] {rel_p}: {msg}")
                elif lower_fn.endswith((".cpp", ".h", ".cs")) and src.strip():
                    ok, msg = self.validate_brace_language_balance(src, is_css=False, allow_regex=False)
                    if not ok:
                        errors.append(f"❌ [C/C++/C# BRACE] {rel_p}: {msg}")
                elif lower_fn.endswith(".json") and src.strip() and fn != os.path.basename(VAULT_FILE):
                    try:
                        json.loads(src)
                    except Exception as e:
                        errors.append(f"❌ [JSON INVALID] {rel_p}: {e}")

        report = [
            f"=== BÁO CÁO KIỂM TRA SỨC KHỎE TOÀN DỰ ÁN ({os.path.basename(os.path.abspath(root_dir))}) ===",
            f"- Tổng số tệp mã nguồn đã kiểm tra: {checked_cnt} tệp",
            f"- Số tệp phát hiện lỗi cú pháp / lệch ngoặc: {len(errors)} tệp",
            f"- Số tệp đang bật khiên làm rối Cat Shield: {len(obfuscated_list)} tệp ({', '.join(obfuscated_list) if obfuscated_list else 'Không có'})",
            ""
        ]
        if not errors:
            report.append("✅ TUYỆT VỜI! Toàn bộ các tệp Python, JS/TS, CSS, C++/C# và JSON trong dự án đều hợp lệ 100%, không có lỗi cú pháp!")
        else:
            report.append("⚠️ DANH SÁCH CHI TIẾT CÁC TỆP ĐANG CÓ LỖI:")
            report.extend(errors)
        return "\n".join(report), len(errors)

    def scan_project_ast_map(self, root_dir):
        ignore_dirs = {".git", "__pycache__", "venv", ".venv", "build", "dist", ".idea", ".vscode", "node_modules", "bin", "obj", "target"}
        output = []
        output.append(f"=== SƠ ĐỒ CẤU TRÚC ĐA NGÔN NGỮ V5.0 (PY + JS/TS/VUE + HTML/CSS + C/C++/C#/SQL): {os.path.basename(os.path.abspath(root_dir))} ===")

        py_files = []
        js_files = []
        clike_files = []
        html_files = []

        output.append("\n[1. CÂY THƯ MỤC]")
        for curr_root, dirs, files in os.walk(root_dir):
            dirs[:] = [d for d in sorted(dirs) if d not in ignore_dirs]
            rel_dir = os.path.relpath(curr_root, root_dir).replace("\\", "/")
            depth = 0 if rel_dir == "." else rel_dir.count("/") + 1
            indent = "  " * depth
            folder_name = os.path.basename(curr_root) if rel_dir != "." else "."
            output.append(f"{indent}📁 {folder_name}/")
            sub_indent = "  " * (depth + 1)
            for f in sorted(files):
                if f.endswith(".bak"):
                    continue
                if f.lower().endswith(SUPPORTED_CODE_EXTENSIONS):
                    output.append(f"{sub_indent}📄 {f}")
                full_p = os.path.join(curr_root, f)
                rel_p = os.path.relpath(full_p, root_dir).replace("\\", "/")
                if f.endswith((".py", ".pyw")):
                    py_files.append((rel_p, full_p))
                elif f.endswith((".js", ".mjs", ".ts", ".jsx", ".tsx", ".vue", ".svelte")):
                    js_files.append((rel_p, full_p))
                elif f.endswith((".c", ".cpp", ".cc", ".h", ".hpp", ".cs", ".java", ".go", ".rs")):
                    clike_files.append((rel_p, full_p))
                elif f.endswith((".html", ".htm")):
                    html_files.append((rel_p, full_p))

        if py_files:
            output.append("\n[2. CHI TIẾT CLASS & HÀM TRONG TỪNG TỆP PYTHON]")
            for rel_p, full_p in py_files:
                output.append("\n-----------------------------------------")
                output.append(f"FILE: {rel_p}")
                try:
                    src = read_text_file_safe(full_p)
                    if not src.strip():
                        output.append("  (Tệp rỗng)")
                        continue
                    if "NIVIDA-CAT-SHIELD-OBFUSCATED" in src[:350]:
                        output.append("  [🔒 ĐANG BẬT KHIÊN BẢO MẬT CAT SHIELD - Mã nguồn đã được làm rối chống AI]")
                        continue
                    tree = ast.parse(src)
                    for node in tree.body:
                        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            args = [a.arg for a in node.args.args]
                            output.append(f"  [PY FUNC] {node.name}({', '.join(args)}) [Dòng {node.lineno}-{node.end_lineno}]")
                        elif isinstance(node, ast.ClassDef):
                            output.append(f"  [PY CLASS] {node.name} [Dòng {node.lineno}-{node.end_lineno}]")
                            for sub in node.body:
                                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                    m_args = [a.arg for a in sub.args.args]
                                    output.append(f"    - {node.name}.{sub.name}({', '.join(m_args)}) [Dòng {sub.lineno}-{sub.end_lineno}]")
                except Exception as e:
                    output.append(f"  [LỖI ĐỌC AST]: {e}")

        if js_files:
            output.append("\n[3. CHI TIẾT CLASS & HÀM TRONG TỆP JAVASCRIPT / TYPESCRIPT / VUE]")
            fn_pat = re.compile(r"^[ \t]*\(?\s*(?:export\s+)?(?:async\s+)?function\s+([a-zA-Z0-9_$]+)\s*\(([^)]*)\)", re.MULTILINE)
            cls_pat = re.compile(r"^[ \t]*(?:export\s+)?class\s+([a-zA-Z0-9_$]+)", re.MULTILINE)
            win_pat = re.compile(r"^[ \t]*window\.([a-zA-Z0-9_$]+)\s*=", re.MULTILINE)
            for rel_p, full_p in js_files:
                output.append("\n-----------------------------------------")
                output.append(f"FILE: {rel_p}")
                try:
                    src = read_text_file_safe(full_p)
                    if "NIVIDA-CAT-SHIELD-OBFUSCATED" in src[:350]:
                        output.append("  [🔒 ĐANG BẬT KHIÊN BẢO MẬT CAT SHIELD - Mã nguồn JS đã làm rối đa hình]")
                        continue
                    wins = win_pat.findall(src)
                    if wins:
                        output.append(f"  [WINDOW EXPORTS]: {', '.join(wins[:15])}")
                    for cm in cls_pat.finditer(src):
                        output.append(f"  [JS CLASS] {cm.group(1)}")
                    for m in fn_pat.finditer(src):
                        output.append(f"  [JS FUNC] {m.group(1)}({m.group(2).strip()})")
                except Exception as e:
                    output.append(f"  [LỖI ĐỌC JS]: {e}")

        if clike_files:
            output.append("\n[4. CHI TIẾT CLASS & HÀM TRONG TỆP C / C++ / C# / JAVA / GO / RUST]")
            c_cls_pat = re.compile(r"^[ \t]*(?:public\s+|private\s+|internal\s+|abstract\s+|sealed\s+)*(?:class|struct|interface)\s+([a-zA-Z0-9_]+)", re.MULTILINE)
            c_fn_pat = re.compile(r"^[ \t]*(?:public|private|protected|internal|static|virtual|override|inline|constexpr|func|fn|\s)*[a-zA-Z0-9_<>\[\]:,\*\s&]+\b([a-zA-Z0-9_:]+)\s*\(([^;{}]*)\)\s*(?:->\s*[^{]+)?(?:const\s*)?\{", re.MULTILINE)
            for rel_p, full_p in clike_files:
                output.append("\n-----------------------------------------")
                output.append(f"FILE: {rel_p}")
                try:
                    src = read_text_file_safe(full_p)
                    for cm in c_cls_pat.finditer(src):
                        output.append(f"  [CLASS/STRUCT] {cm.group(1)}")
                    for fm in c_fn_pat.finditer(src):
                        fn_name = fm.group(1)
                        if fn_name not in ("if", "for", "while", "switch", "catch"):
                            output.append(f"  [FUNC/METHOD] {fn_name}({fm.group(2).strip()})")
                except Exception as e:
                    output.append(f"  [LỖI ĐỌC C/C++/C#]: {e}")

        if html_files:
            output.append("\n[5. DANH SÁCH ID CHÍNH TRONG TỆP HTML]")
            id_pat = re.compile(r"<([a-zA-Z0-9\-]+)\b[^>]*\bid\s*=\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)
            for rel_p, full_p in html_files:
                output.append(f"\nFILE: {rel_p}")
                try:
                    src = read_text_file_safe(full_p)
                    found_ids = [f"<{m.group(1)} id='{m.group(2)}'>" for m in id_pat.finditer(src)]
                    output.append("  " + ", ".join(found_ids[:25]))
                except Exception:
                    pass

        return "\n".join(output)


class SmartPatcherGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.patcher = ASTSmartPatcher()
        self.architect = ProjectTreeArchitect()
        self.vault = BackupVaultManager()
        self.relocator = SmartRelocationEngineV5()
        self.current_reloc_plan = None
        self.staged_files = {}
        self.original_files = {}
        self.last_validation_logs = ""
        self.setWindowTitle("AI Smart Vibe-Coding Studio V5.0 (Multi-Language AST + Auto-Rewrite Relocation Engine + Bak Cleaner)")
        self.setWindowIcon(self.generate_studio_icon())
        self.resize(1240, 860)
        self.setup_styles()
        self.init_ui()

    def generate_studio_icon(self):
        pix = QPixmap(64, 64)
        pix.fill(QColor(0, 0, 0, 0))
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        grad = QLinearGradient(0, 0, 64, 64)
        grad.setColorAt(0.0, QColor("#0284c7"))
        grad.setColorAt(1.0, QColor("#7c3aed"))
        p.setBrush(QBrush(grad))
        p.setPen(QPen(QColor("#38bdf8"), 3))
        p.drawRoundedRect(QRectF(4, 4, 56, 56), 14, 14)
        p.setPen(QPen(QColor("#ffffff"), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(QPointF(22, 22), QPointF(14, 32))
        p.drawLine(QPointF(14, 32), QPointF(22, 42))
        p.drawLine(QPointF(42, 22), QPointF(50, 32))
        p.drawLine(QPointF(50, 32), QPointF(42, 42))
        p.setPen(QPen(QColor("#facc15"), 4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(35, 18), QPointF(29, 46))
        p.end()
        return QIcon(pix)

    def export_ico_file(self):
        ico_path = os.path.join(self.dir_input.text().strip(), "app_icon.ico")
        pix = self.generate_studio_icon().pixmap(64, 64)
        if pix.save(ico_path, "ICO"):
            cmd = "python -m nuitka --standalone --onefile --windows-console-mode=disable --enable-plugin=pyside6 --windows-icon-from-ico=app_icon.ico --output-filename=SmartVibePatcherV5.exe smart_patcher.py"
            QApplication.clipboard().setText(cmd)
            QMessageBox.information(
                self,
                "Đã Tạo Icon & Copy Lệnh Build Nuitka",
                f"Đã tạo tệp icon tại:\n{ico_path}\n\nĐồng thời đã Copy sẵn lệnh đóng gói Nuitka .exe vào Clipboard:\n{cmd}"
            )

    def setup_styles(self):
        self.setStyleSheet(STUDIO_STYLESHEET)

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        dir_row = QHBoxLayout()
        dir_row.addWidget(QLabel("📁 Thư Mục Dự Án Đang Làm Việc:"))
        self.dir_input = QLineEdit(os.path.abspath("."))
        dir_row.addWidget(self.dir_input, 1)
        btn_browse = QPushButton("Chọn Thư Mục...")
        btn_browse.clicked.connect(self.browse_root_dir)
        dir_row.addWidget(btn_browse)

        btn_clean_bak_top = QPushButton("🧹 Dọn Sạch Tệp .bak & Cache")
        btn_clean_bak_top.setStyleSheet("background-color: #dc2626;")
        btn_clean_bak_top.clicked.connect(self.clean_bak_files_action)
        dir_row.addWidget(btn_clean_bak_top)

        btn_gen_ico = QPushButton("🎨 Tạo Icon & Copy Lệnh Nuitka EXE")
        btn_gen_ico.setStyleSheet("background-color: #7c3aed;")
        btn_gen_ico.clicked.connect(self.export_ico_file)
        dir_row.addWidget(btn_gen_ico)
        main_layout.addLayout(dir_row)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        self.tab_architect = QWidget()
        self.tab_patcher = QWidget()
        self.tab_vault = QWidget()
        self.tab_mapper = QWidget()
        self.tab_guide = QWidget()
        self.tab_organizer = QWidget()

        self.tabs.addTab(self.tab_architect, "🏗️ 1. Khởi Tạo Dự Án")
        self.tabs.addTab(self.tab_patcher, "🛠️ 2. Nạp Gói Update (V5.0)")
        self.tabs.addTab(self.tab_vault, "⏪ 3. Kho Backup & Dọn Rác .bak")
        self.tabs.addTab(self.tab_mapper, "🗺️ 4. Quét Sơ Đồ & Khám Sức Khỏe")
        self.tabs.addTab(self.tab_guide, "📖 5. Khung Prompt V5.0")
        self.tabs.addTab(self.tab_organizer, "🗂️ 6. Quy Hoạch Tệp Lẻ & Tự Sửa Link")

        self.build_architect_tab()
        self.build_patcher_tab()
        self.build_vault_tab()
        self.build_mapper_tab()
        self.build_guide_tab()
        self.build_organizer_tab()
        self.refresh_vault_ui()
        self.load_suggested_relocation_map()

    def browse_root_dir(self):
        folder = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Gốc Dự Án", self.dir_input.text())
        if folder:
            self.dir_input.setText(folder)
            self.refresh_vault_ui()
            self.load_suggested_relocation_map()

    def build_architect_tab(self):
        layout = QVBoxLayout(self.tab_architect)

        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("⚡ Nạp Mẫu Cấu Trúc Nhanh:"))
        btn_p1 = QPushButton("Mẫu Web Python/JS")
        btn_p1.clicked.connect(lambda: self.tree_editor.setPlainText(PRESET_TREES["syncspace_web"]))
        btn_p2 = QPushButton("Mẫu C++ Engine")
        btn_p2.clicked.connect(lambda: self.tree_editor.setPlainText(PRESET_TREES["cpp_game_engine"]))
        btn_p3 = QPushButton("Mẫu C# .NET")
        btn_p3.clicked.connect(lambda: self.tree_editor.setPlainText(PRESET_TREES["csharp_dotnet"]))
        preset_row.addWidget(btn_p1)
        preset_row.addWidget(btn_p2)
        preset_row.addWidget(btn_p3)
        preset_row.addStretch()
        layout.addLayout(preset_row)

        splitter = QSplitter(Qt.Vertical)

        top_w = QWidget()
        top_l = QVBoxLayout(top_w)
        top_l.setContentsMargins(0, 0, 0, 0)
        top_l.addWidget(QLabel("🌳 Nhập Sơ Đồ Cây Thư Mục Dự Án:"))
        self.tree_editor = QPlainTextEdit()
        self.tree_editor.setPlainText(PRESET_TREES["syncspace_web"])
        top_l.addWidget(self.tree_editor)
        splitter.addWidget(top_w)

        bot_w = QWidget()
        bot_l = QVBoxLayout(bot_w)
        bot_l.setContentsMargins(0, 0, 0, 0)
        bot_l.addWidget(QLabel("📖 Bộ Khung Prompt Chuẩn V5.0 (Có kèm mẫu ví dụ):"))
        self.arch_prompt_box = QPlainTextEdit()
        self.arch_prompt_box.setPlainText(STANDARD_PROMPT_TEMPLATE)
        bot_l.addWidget(self.arch_prompt_box)
        splitter.addWidget(bot_w)

        splitter.setSizes([280, 340])
        layout.addWidget(splitter, 1)

        btn_row = QHBoxLayout()
        btn_create_proj = QPushButton("📁 BƯỚC 1: CHỌN VỊ TRÍ & TẠO PROJECT TRÊN Ổ ĐĨA")
        btn_create_proj.setStyleSheet("background-color: #16a34a; padding: 12px; font-size: 14px;")
        btn_create_proj.clicked.connect(self.create_project_from_tree)

        btn_vibe_prompt = QPushButton("📋 BƯỚC 2: COPY (CÂY THƯ MỤC + PROMPT V5.0) ĐỂ GỬI AI")
        btn_vibe_prompt.setStyleSheet("background-color: #9333ea; padding: 12px; font-size: 14px;")
        btn_vibe_prompt.clicked.connect(self.copy_initial_vibe_prompt)

        btn_row.addWidget(btn_create_proj)
        btn_row.addWidget(btn_vibe_prompt)
        layout.addLayout(btn_row)

    def create_project_from_tree(self):
        tree_txt = self.tree_editor.toPlainText().strip()
        if not tree_txt:
            QMessageBox.warning(self, "Trống", "Vui lòng nhập cấu trúc cây thư mục!")
            return
        parent_dir = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Cha Để Đặt Project Mới", self.dir_input.text())
        if not parent_dir:
            return
        try:
            proj_root, dirs, files = self.architect.build_project_on_disk(parent_dir, tree_txt)
            self.dir_input.setText(proj_root)
            self.refresh_vault_ui()
            QMessageBox.information(
                self,
                "Khởi Tạo Project Thành Công",
                f"Đã tạo khung dự án tại:\n{proj_root}\n\n- Số thư mục con: {len(dirs)}\n- Số tệp khởi tạo: {len(files)}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Lỗi Tạo Project", f"Không thể tạo project:\n{e}")

    def copy_initial_vibe_prompt(self):
        tree_txt = self.tree_editor.toPlainText().strip()
        prompt_tpl = self.arch_prompt_box.toPlainText().strip()
        combined = f"{prompt_tpl}\n\n=== CẤU TRÚC THƯ MỤC DỰ ÁN ===\n{tree_txt}\n"
        QApplication.clipboard().setText(combined)
        QMessageBox.information(self, "Đã Copy Thành Công", "Đã copy vào Clipboard!")

    def build_patcher_tab(self):
        layout = QVBoxLayout(self.tab_patcher)

        top_btns = QHBoxLayout()
        btn_load = QPushButton("📂 Nạp Tệp Gói Update (.txt)")
        btn_load.setStyleSheet("background-color: #2563eb;")
        btn_load.clicked.connect(self.load_patch_file)

        self.patch_label_input = QLineEdit()
        self.patch_label_input.setPlaceholderText("Ghi chú tên phiên update (VD: Patch 30)...")

        btn_save_txt = QPushButton("💾 Lưu Ô Này Ra .txt")
        btn_save_txt.clicked.connect(self.save_patch_file)

        btn_clear = QPushButton("🧹 Xóa Trắng")
        btn_clear.setStyleSheet("background-color: #475569;")
        btn_clear.clicked.connect(self.clear_patch_editor)

        top_btns.addWidget(btn_load)
        top_btns.addWidget(self.patch_label_input, 1)
        top_btns.addWidget(btn_save_txt)
        top_btns.addWidget(btn_clear)
        layout.addLayout(top_btns)

        splitter = QSplitter(Qt.Vertical)

        editor_widget = QWidget()
        ed_layout = QVBoxLayout(editor_widget)
        ed_layout.setContentsMargins(0, 0, 0, 0)
        ed_layout.addWidget(QLabel("📝 Nội Dung Gói Update (Hỗ trợ PY/JS/TS/Vue/HTML/CSS/C++/C#/SQL + Tự động định vị tệp đã quy hoạch):"))
        self.patch_editor = QPlainTextEdit()
        self.patch_editor.setPlaceholderText("Dán các khối === PATCH_START === ... === PATCH_END === vào đây...")
        self.patch_editor.textChanged.connect(self.on_patch_text_changed)
        ed_layout.addWidget(self.patch_editor)
        splitter.addWidget(editor_widget)

        log_widget = QWidget()
        lg_layout = QVBoxLayout(log_widget)
        lg_layout.setContentsMargins(0, 0, 0, 0)

        act_row = QHBoxLayout()
        self.btn_dry_run = QPushButton("🧪 BƯỚC 1: Kiểm Tra & Chạy Thử (Dry-Run)")
        self.btn_dry_run.setStyleSheet("background-color: #d97706; padding: 11px;")
        self.btn_dry_run.clicked.connect(self.run_dry_validation)

        self.btn_diff_view = QPushButton("🔍 Xem Chi Tiết Thay Đổi (Diff +/-)")
        self.btn_diff_view.setStyleSheet("background-color: #0284c7; padding: 11px;")
        self.btn_diff_view.setEnabled(False)
        self.btn_diff_view.clicked.connect(self.toggle_diff_preview)

        self.btn_apply = QPushButton("🚀 BƯỚC 2: Kích Hoạt Lưu Đè Nguyên Tử (Atomic Write)")
        self.btn_apply.setStyleSheet("background-color: #16a34a; padding: 11px;")
        self.btn_apply.setEnabled(False)
        self.btn_apply.clicked.connect(self.apply_staged_patches)

        act_row.addWidget(self.btn_dry_run)
        act_row.addWidget(self.btn_diff_view)
        act_row.addWidget(self.btn_apply)
        lg_layout.addLayout(act_row)

        self.lbl_summary = QLabel("📊 Trạng thái: Chưa kiểm tra gói update.")
        self.lbl_summary.setStyleSheet("color: #38bdf8; font-size: 14px;")
        lg_layout.addWidget(self.lbl_summary)

        self.log_output = QPlainTextEdit()
        self.log_output.setReadOnly(True)
        lg_layout.addWidget(self.log_output)

        copy_row = QHBoxLayout()
        btn_copy_all_log = QPushButton("📋 Copy Toàn Bộ Log")
        btn_copy_all_log.clicked.connect(lambda: QApplication.clipboard().setText(self.log_output.toPlainText()))
        btn_copy_err_log = QPushButton("⚠️ Copy Riêng Các Dòng Lỗi Gửi AI Fix")
        btn_copy_err_log.setStyleSheet("background-color: #dc2626;")
        btn_copy_err_log.clicked.connect(self.copy_failed_logs)
        copy_row.addWidget(btn_copy_all_log)
        copy_row.addWidget(btn_copy_err_log)
        lg_layout.addLayout(copy_row)

        splitter.addWidget(log_widget)
        splitter.setSizes([350, 290])
        layout.addWidget(splitter)

    def build_vault_tab(self):
        layout = QVBoxLayout(self.tab_vault)

        top_info_row = QHBoxLayout()
        self.lbl_vault_stats = QLabel(f"📦 Kho lưu trữ: {VAULT_FILE}")
        self.lbl_vault_stats.setStyleSheet("color: #38bdf8;")
        top_info_row.addWidget(self.lbl_vault_stats, 1)

        btn_clean_bak = QPushButton("🧹 Quét & Xóa Sạch Tệp .bak / __pycache__ Trong Dự Án")
        btn_clean_bak.setStyleSheet("background-color: #dc2626;")
        btn_clean_bak.clicked.connect(self.clean_bak_files_action)
        top_info_row.addWidget(btn_clean_bak)

        btn_clear_vault = QPushButton("🗑️ Xóa Lịch Sử Backup Của Dự Án Này")
        btn_clear_vault.setStyleSheet("background-color: #be123c;")
        btn_clear_vault.clicked.connect(self.clear_current_project_vault)
        top_info_row.addWidget(btn_clear_vault)
        layout.addLayout(top_info_row)

        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("🗂️ Chọn Dự Án Đã Lưu:"))
        self.project_combo = QComboBox()
        self.project_combo.currentIndexChanged.connect(self.on_vault_project_changed)
        filter_row.addWidget(self.project_combo, 1)

        btn_snap_now = QPushButton("📸 Tạo Bản Sao Lưu Thủ Công Toàn Dự Án Ngay")
        btn_snap_now.setStyleSheet("background-color: #16a34a;")
        btn_snap_now.clicked.connect(self.create_manual_snapshot)
        filter_row.addWidget(btn_snap_now)
        layout.addLayout(filter_row)

        ses_row = QHBoxLayout()
        ses_row.addWidget(QLabel("🕒 Chọn Phiên Lưu (Session):"))
        self.session_combo = QComboBox()
        self.session_combo.currentIndexChanged.connect(self.on_vault_session_changed)
        ses_row.addWidget(self.session_combo, 1)
        layout.addLayout(ses_row)

        action_row = QHBoxLayout()
        btn_restore_before = QPushButton("⏪ Khôi Phục Về TRƯỚC Khi Update Phiên Này (Rollback)")
        btn_restore_before.setStyleSheet("background-color: #ea580c; padding: 10px;")
        btn_restore_before.clicked.connect(lambda: self.restore_selected_session(mode="before"))

        btn_restore_after = QPushButton("🔄 Khôi Phục Về SAU Khi Update Phiên Này")
        btn_restore_after.setStyleSheet("background-color: #0284c7; padding: 10px;")
        btn_restore_after.clicked.connect(lambda: self.restore_selected_session(mode="after"))

        btn_export_ai = QPushButton("🤖 Copy Hồ Sơ Phiên Này Để Gửi AI")
        btn_export_ai.setStyleSheet("background-color: #9333ea; padding: 10px;")
        btn_export_ai.clicked.connect(self.export_session_for_ai)

        action_row.addWidget(btn_restore_before)
        action_row.addWidget(btn_restore_after)
        action_row.addWidget(btn_export_ai)
        layout.addLayout(action_row)

        self.vault_preview = QPlainTextEdit()
        self.vault_preview.setReadOnly(True)
        layout.addWidget(self.vault_preview)

    def build_mapper_tab(self):
        layout = QVBoxLayout(self.tab_mapper)
        btn_row = QHBoxLayout()
        btn_scan = QPushButton("🔍 1. Quét Cấu Trúc Thư Mục & Sơ Đồ Hàm (PY + JS/TS + HTML + C/C++/C#)")
        btn_scan.setStyleSheet("background-color: #16a34a; padding: 10px;")
        btn_scan.clicked.connect(self.scan_project_structure)

        btn_audit = QPushButton("🩺 2. Khám Sức Khỏe Toàn Dự Án (Tìm Tệp Lỗi Cú Pháp / Lệch Ngoặc)")
        btn_audit.setStyleSheet("background-color: #d97706; padding: 10px;")
        btn_audit.clicked.connect(self.run_project_health_audit)

        btn_copy_map = QPushButton("📋 Copy Kết Quả Gửi Cho AI")
        btn_copy_map.clicked.connect(lambda: QApplication.clipboard().setText(self.map_output.toPlainText()))

        btn_row.addWidget(btn_scan)
        btn_row.addWidget(btn_audit)
        btn_row.addWidget(btn_copy_map)
        layout.addLayout(btn_row)

        self.map_output = QPlainTextEdit()
        self.map_output.setReadOnly(True)
        layout.addWidget(self.map_output)

    def build_guide_tab(self):
        layout = QVBoxLayout(self.tab_guide)

        btn_row = QHBoxLayout()
        btn_copy_prompt = QPushButton("📋 1. Copy Khung Prompt Chuẩn V5.0 (Kèm Mẫu Ví Dụ)")
        btn_copy_prompt.setStyleSheet("background-color: #9333ea; padding: 11px;")
        btn_copy_prompt.clicked.connect(lambda: QApplication.clipboard().setText(self.guide_text.toPlainText()))

        btn_copy_combo = QPushButton("🚀 2. Copy Khung Prompt V5.0 + Sơ Đồ Dự Án Hiện Tại")
        btn_copy_combo.setStyleSheet("background-color: #16a34a; padding: 11px;")
        btn_copy_combo.clicked.connect(self.copy_prompt_with_project_ast)

        btn_row.addWidget(btn_copy_prompt)
        btn_row.addWidget(btn_copy_combo)
        layout.addLayout(btn_row)

        self.guide_text = QPlainTextEdit()
        self.guide_text.setPlainText(STANDARD_PROMPT_TEMPLATE)
        layout.addWidget(self.guide_text)

    def build_organizer_tab(self):
        layout = QVBoxLayout(self.tab_organizer)

        info = QLabel(
            "🗂️ Công Cụ Quy Hoạch Tệp Lẻ & Tự Sửa Link Toàn Dự Án (Smart Relocation Engine V5.0): "
            "Tự động phát hiện tệp lẻ ở thư mục gốc, phân tích mọi ràng buộc import / đường dẫn trên toàn dự án và tự động cập nhật khi di chuyển!"
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #38bdf8; font-size: 13px;")
        layout.addWidget(info)

        splitter = QSplitter(Qt.Vertical)

        top_w = QWidget()
        top_l = QVBoxLayout(top_w)
        top_l.setContentsMargins(0, 0, 0, 0)
        top_l.addWidget(QLabel("📝 Bản Đồ Di Chuyển Tệp (Cú pháp: đường_dẫn_cũ -> đường_dẫn_mới):"))
        self.reloc_map_editor = QPlainTextEdit()
        top_l.addWidget(self.reloc_map_editor)
        splitter.addWidget(top_w)

        bot_w = QWidget()
        bot_l = QVBoxLayout(bot_w)
        bot_l.setContentsMargins(0, 0, 0, 0)

        btn_row = QHBoxLayout()
        btn_suggest = QPushButton("🔍 1. Tự Động Đề Xuất Tệp Lẻ")
        btn_suggest.setStyleSheet("background-color: #0284c7; padding: 10px;")
        btn_suggest.clicked.connect(self.load_suggested_relocation_map)

        btn_analyze = QPushButton("🧪 2. Phân Tích Ràng Buộc & Xem Trước Thay Đổi")
        btn_analyze.setStyleSheet("background-color: #d97706; padding: 10px;")
        btn_analyze.clicked.connect(self.analyze_relocation_action)

        self.btn_exec_reloc = QPushButton("🚀 3. Thực Thi Di Chuyển & Tự Sửa Link Toàn Dự Án")
        self.btn_exec_reloc.setStyleSheet("background-color: #16a34a; padding: 10px;")
        self.btn_exec_reloc.setEnabled(False)
        self.btn_exec_reloc.clicked.connect(self.execute_relocation_action)

        btn_undo_reloc = QPushButton("⏪ 4. Hoàn Tác (Đưa Về Thư Mục Gốc)")
        btn_undo_reloc.setStyleSheet("background-color: #ea580c; padding: 10px;")
        btn_undo_reloc.clicked.connect(self.undo_relocation_action)

        btn_row.addWidget(btn_suggest)
        btn_row.addWidget(btn_analyze)
        btn_row.addWidget(self.btn_exec_reloc)
        btn_row.addWidget(btn_undo_reloc)
        bot_l.addLayout(btn_row)

        self.organizer_output = QPlainTextEdit()
        self.organizer_output.setReadOnly(True)
        bot_l.addWidget(self.organizer_output)
        splitter.addWidget(bot_w)

        splitter.setSizes([240, 360])
        layout.addWidget(splitter, 1)

    def load_suggested_relocation_map(self):
        root_dir = self.dir_input.text().strip()
        if not os.path.isdir(root_dir):
            return
        suggested = self.relocator.suggest_relocation_map_for_project(root_dir)
        self.reloc_map_editor.setPlainText(suggested)
        self.current_reloc_plan = None
        self.btn_exec_reloc.setEnabled(False)
        self.organizer_output.setPlainText("Đã tạo bản đồ đề xuất phía trên. Hãy bấm [🧪 2. Phân Tích Ràng Buộc] để kiểm tra trước khi di chuyển.")

    def analyze_relocation_action(self):
        root_dir = self.dir_input.text().strip()
        if not os.path.isdir(root_dir):
            return
        map_txt = self.reloc_map_editor.toPlainText()
        plan_bundle, report_str = self.relocator.analyze_relocation_plan(root_dir, map_txt)
        self.current_reloc_plan = plan_bundle
        self.organizer_output.setPlainText(report_str)
        self.btn_exec_reloc.setEnabled(plan_bundle is not None)

    def execute_relocation_action(self):
        root_dir = self.dir_input.text().strip()
        if not os.path.isdir(root_dir) or not self.current_reloc_plan:
            return
        ses_id, moved_cnt, mod_cnt, init_dirs = self.relocator.execute_relocation_plan(
            root_dir, self.current_reloc_plan, self.vault
        )
        self.btn_exec_reloc.setEnabled(False)
        self.refresh_vault_ui()
        init_note = f"\n- Đã tạo tự động __init__.py: {', '.join(init_dirs)}" if init_dirs else ""
        self.organizer_output.appendPlainText(
            f"\n==========================================\n"
            f"✅ HOÀN TẤT QUY HOẠCH (Mã phiên Backup: {ses_id}):\n"
            f"- Đã di chuyển: {moved_cnt} tệp\n"
            f"- Đã tự động cập nhật liên kết/import trong: {mod_cnt} tệp{init_note}"
        )
        QMessageBox.information(
            self,
            "Quy Hoạch Thành Công",
            f"Đã di chuyển {moved_cnt} tệp, tự động cập nhật liên kết trong {mod_cnt} tệp và lưu phiên '{ses_id}' vào Kho Backup!"
        )

    def undo_relocation_action(self):
        root_dir = self.dir_input.text().strip()
        if not os.path.isdir(root_dir):
            return
        ok, msg = self.relocator.undo_last_relocation(root_dir, self.vault)
        self.refresh_vault_ui()
        self.load_suggested_relocation_map()
        if ok:
            QMessageBox.information(self, "Hoàn Tác Thành Công", msg)
        else:
            QMessageBox.warning(self, "Thông Báo", msg)

    def clean_bak_files_action(self):
        root_dir = self.dir_input.text().strip()
        if not os.path.isdir(root_dir):
            return
        bak_list, size_kb = self.vault.scan_bak_files_in_project(root_dir)
        if not bak_list:
            QMessageBox.information(self, "Sạch Sẽ", "Dự án hiện không có tệp .bak hay tệp tạm nào!")
            return
        ans = QMessageBox.question(
            self,
            "Xác Nhận Dọn Rác .bak",
            f"Tìm thấy {len(bak_list)} tệp .bak / tệp tạm ({size_kb} KB) và các thư mục __pycache__.\n"
            "Bạn đã có Kho Backup JSON an toàn, bạn có muốn xóa sạch toàn bộ tệp .bak này không?",
            QMessageBox.Yes | QMessageBox.No
        )
        if ans == QMessageBox.Yes:
            deleted_cnt, freed_kb = self.vault.delete_all_bak_files(root_dir)
            self.refresh_vault_ui()
            QMessageBox.information(self, "Đã Dọn Sạch", f"Đã xóa sạch {deleted_cnt} tệp .bak ({freed_kb} KB) và __pycache__!")

    def clear_current_project_vault(self):
        proj_path = self.project_combo.currentData()
        if not proj_path:
            return
        ans = QMessageBox.question(
            self,
            "Xóa Lịch Sử Phiên Backup",
            f"Bạn có chắc muốn xóa lịch sử các phiên sao lưu của dự án:\n{proj_path}\nđể giải phóng dung lượng tệp smart_backups_vault.json không?",
            QMessageBox.Yes | QMessageBox.No
        )
        if ans == QMessageBox.Yes:
            self.vault.clear_project_sessions(proj_path)
            self.refresh_vault_ui()
            QMessageBox.information(self, "Đã Xóa", "Đã làm sạch lịch sử phiên backup của dự án!")

    def run_project_health_audit(self):
        root_dir = self.dir_input.text().strip()
        if not os.path.isdir(root_dir):
            return
        report, err_cnt = self.patcher.audit_entire_project_health(root_dir)
        self.map_output.setPlainText(report)
        if err_cnt == 0:
            QMessageBox.information(self, "Sức Khỏe Dự Án Tốt", "Toàn bộ tệp mã nguồn trong dự án đều hợp lệ 100%!")
        else:
            QMessageBox.warning(self, "Phát Hiện Lỗi Cú Pháp", f"Phát hiện {err_cnt} tệp có lỗi cú pháp hoặc lệch ngoặc. Hãy xem chi tiết trên màn hình!")

    def copy_prompt_with_project_ast(self):
        root_dir = self.dir_input.text().strip()
        ast_map = ""
        if os.path.isdir(root_dir):
            ast_map = self.patcher.scan_project_ast_map(root_dir)
        combined = self.guide_text.toPlainText().strip() + "\n\n" + ast_map
        QApplication.clipboard().setText(combined)
        QMessageBox.information(self, "Đã Copy Thành Công", "Đã copy Khung Prompt V5.0 + Sơ đồ dự án vào Clipboard!")

    def on_patch_text_changed(self):
        self.btn_apply.setEnabled(False)
        self.btn_diff_view.setEnabled(False)

    def load_patch_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Chọn Tệp Gói Update", self.dir_input.text(), "Text/Patch Files (*.txt *.patch);;All Files (*)")
        if path:
            self.patch_editor.setPlainText(read_text_file_safe(path))
            self.patch_label_input.setText(os.path.basename(path))
            self.run_dry_validation()

    def save_patch_file(self):
        path, _ = QFileDialog.getSaveFileName(self, "Lưu Gói Update Thành .txt", os.path.join(self.dir_input.text(), "update_patch.txt"), "Text Files (*.txt)")
        if path:
            write_text_file_atomic(path, self.patch_editor.toPlainText())
            QMessageBox.information(self, "Đã lưu", f"Đã lưu gói update vào:\n{path}")

    def clear_patch_editor(self):
        self.patch_editor.clear()
        self.log_output.clear()
        self.staged_files.clear()
        self.original_files.clear()
        self.lbl_summary.setText("📊 Trạng thái: Đã xóa trắng.")

    def scan_project_structure(self):
        root_dir = self.dir_input.text().strip()
        if not os.path.isdir(root_dir):
            QMessageBox.warning(self, "Lỗi", "Thư mục gốc không tồn tại!")
            return
        report = self.patcher.scan_project_ast_map(root_dir)
        self.map_output.setPlainText(report)

    def toggle_diff_preview(self):
        if not self.staged_files:
            return
        current_txt = self.log_output.toPlainText()
        if current_txt.startswith("=== BẢNG SO SÁNH KHÁC BIỆT (UNIFIED DIFF) ==="):
            self.log_output.setPlainText(self.last_validation_logs)
            self.btn_diff_view.setText("🔍 Xem Chi Tiết Thay Đổi (Diff +/-)")
            return

        diff_blocks = ["=== BẢNG SO SÁNH KHÁC BIỆT (UNIFIED DIFF) ==="]
        for rel_file, new_content in self.staged_files.items():
            old_content = self.original_files.get(rel_file, "")
            if old_content == new_content:
                continue
            diff_lines = list(difflib.unified_diff(
                old_content.splitlines(),
                new_content.splitlines(),
                fromfile=f"a/{rel_file}",
                tofile=f"b/{rel_file}",
                lineterm=""
            ))
            diff_blocks.append(f"\n--- TỆP: {rel_file} ({len(diff_lines)} dòng thay đổi) ---")
            diff_blocks.extend(diff_lines[:350])
            if len(diff_lines) > 350:
                diff_blocks.append(f"... (Còn {len(diff_lines) - 350} dòng diff nữa) ...")

        self.log_output.setPlainText("\n".join(diff_blocks))
        self.btn_diff_view.setText("📋 Quay Lại Xem Nhật Ký Kiểm Tra")

    def run_dry_validation(self):
        root_dir = self.dir_input.text().strip()
        raw_patch = self.patch_editor.toPlainText()
        patches, parse_warnings = self.patcher.parse_patch_script_with_diagnostics(raw_patch)

        self.staged_files.clear()
        self.original_files.clear()
        self.log_output.clear()

        logs = list(parse_warnings)

        if not patches:
            self.lbl_summary.setText("❌ Không tìm thấy gói === PATCH_START === hợp lệ nào!")
            self.lbl_summary.setStyleSheet("color: #f87171; font-size: 14px;")
            self.log_output.setPlainText("\n".join(logs) if logs else "Không nhận diện được khối PATCH_START...PATCH_END.")
            self.btn_apply.setEnabled(False)
            self.btn_diff_view.setEnabled(False)
            return

        success_cnt = 0
        fail_cnt = len(parse_warnings)

        for idx, p in enumerate(patches, 1):
            raw_ln = p.get("raw_line", 1)
            try:
                rel_file, full_path = self.patcher.safe_resolve_target_path(root_dir, p["file"])
            except Exception as path_err:
                fail_cnt += 1
                logs.append(f"[GÓI {idx} (Dòng {raw_ln}) - THẤT BẠI] -> {path_err}")
                continue

            p_norm = dict(p)
            p_norm["file"] = rel_file

            if rel_file not in self.staged_files:
                if os.path.exists(full_path):
                    try:
                        content = read_text_file_safe(full_path)
                        self.staged_files[rel_file] = content
                        self.original_files[rel_file] = content
                    except Exception as e:
                        fail_cnt += 1
                        logs.append(f"[GÓI {idx} (Dòng {raw_ln}) - THẤT BẠI] File: {rel_file} -> Lỗi đọc file: {e}")
                        continue
                else:
                    self.staged_files[rel_file] = ""
                    self.original_files[rel_file] = ""

            ok, new_src, msg = self.patcher.apply_single_patch_to_source(self.staged_files[rel_file], p_norm)
            if ok:
                self.staged_files[rel_file] = new_src
                success_cnt += 1
                logs.append(f"[GÓI {idx} (Dòng {raw_ln}) - THÀNH CÔNG] File: {rel_file} | {p['action']} ({p['target']}) -> {msg}")
            else:
                fail_cnt += 1
                logs.append(f"[GÓI {idx} (Dòng {raw_ln}) - THẤT BẠI] File: {rel_file} | {p['action']} ({p['target']}) -> Nguyên nhân: {msg}")

        total = len(patches) + len(parse_warnings)
        self.last_validation_logs = "\n".join(logs)
        self.log_output.setPlainText(self.last_validation_logs)
        self.btn_diff_view.setText("🔍 Xem Chi Tiết Thay Đổi (Diff +/-)")
        self.btn_diff_view.setEnabled(success_cnt > 0)

        if fail_cnt == 0 and success_cnt > 0:
            self.lbl_summary.setText(f"✅ KIỂM TRA HOÀN TẤT: Thành công tuyệt đối {success_cnt}/{total} gói update!")
            self.lbl_summary.setStyleSheet("color: #4ade80; font-size: 14px;")
            self.btn_apply.setEnabled(True)
        elif success_cnt > 0:
            self.lbl_summary.setText(f"⚠️ CẢNH BÁO: Thành công {success_cnt}/{total} gói, Thất bại/Cảnh báo {fail_cnt} mục.")
            self.lbl_summary.setStyleSheet("color: #fbbf24; font-size: 14px;")
            self.btn_apply.setEnabled(True)
        else:
            self.lbl_summary.setText(f"❌ THẤT BẠI TOÀN BỘ: 0/{total} gói thành công.")
            self.lbl_summary.setStyleSheet("color: #f87171; font-size: 14px;")
            self.btn_apply.setEnabled(False)

    def apply_staged_patches(self):
        if not self.staged_files:
            return
        root_dir = self.dir_input.text().strip()
        written_files = []
        try:
            for rel_file, content in self.staged_files.items():
                _, full_path = self.patcher.safe_resolve_target_path(root_dir, rel_file)
                write_text_file_atomic(full_path, content)
                written_files.append(rel_file)

            label = self.patch_label_input.text().strip() or f"Update {len(written_files)} files"
            ses_id = self.vault.create_session_backup(
                root_dir, label, written_files, self.original_files, self.staged_files, is_full_manual=False
            )
            self.refresh_vault_ui()

            self.log_output.appendPlainText("\n==========================================")
            self.log_output.appendPlainText(f"🚀 ĐÃ GHI ĐÈ NGUYÊN TỬ {len(written_files)} TỆP & LƯU VÀO KHO BACKUP (Mã phiên: {ses_id})")
            self.btn_apply.setEnabled(False)
            QMessageBox.information(self, "Hoàn Tất", f"Đã cập nhật {len(written_files)} tệp và lưu phiên '{ses_id}' vào Kho Backup!")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi Ghi File", f"Có lỗi khi ghi đè file:\n{e}")

    def create_manual_snapshot(self):
        root_dir = self.dir_input.text().strip()
        if not os.path.isdir(root_dir):
            return
        all_files = self.vault.collect_project_files(root_dir)
        ses_id = self.vault.create_session_backup(
            root_dir, "Snapshot Thủ Công Toàn Dự Án", list(all_files.keys()), all_files, all_files, is_full_manual=True
        )
        self.refresh_vault_ui()
        QMessageBox.information(self, "Đã Tạo Snapshot", f"Đã lưu toàn bộ {len(all_files)} tệp của dự án vào phiên {ses_id}!")

    def refresh_vault_ui(self):
        projects = self.vault.get_projects()
        vault_kb = self.vault.get_vault_size_kb()
        root_dir = self.dir_input.text().strip()
        bak_list, bak_kb = self.vault.scan_bak_files_in_project(root_dir)
        if hasattr(self, "lbl_vault_stats"):
            self.lbl_vault_stats.setText(
                f"📦 Kho Vault: {vault_kb} KB | 🧹 Tệp .bak rác trong dự án: {len(bak_list)} tệp ({bak_kb} KB)"
            )

        self.project_combo.blockSignals(True)
        self.project_combo.clear()
        curr_norm = os.path.abspath(root_dir).replace("\\", "/")
        selected_idx = 0
        for idx, (proj_path, pdata) in enumerate(projects.items()):
            cnt = len(pdata.get("sessions", []))
            self.project_combo.addItem(f"📁 {pdata.get('project_name')} ({cnt} phiên) - [{proj_path}]", proj_path)
            if proj_path == curr_norm:
                selected_idx = idx
        if self.project_combo.count() > 0:
            self.project_combo.setCurrentIndex(selected_idx)
        self.project_combo.blockSignals(False)
        self.on_vault_project_changed()

    def on_vault_project_changed(self):
        self.session_combo.blockSignals(True)
        self.session_combo.clear()
        proj_path = self.project_combo.currentData()
        projects = self.vault.get_projects()
        if proj_path and proj_path in projects:
            for ses in projects[proj_path].get("sessions", []):
                lbl = f"[{ses['timestamp']}] {ses['session_id']} - {ses['label']} ({len(ses.get('patched_files', []))} tệp)"
                self.session_combo.addItem(lbl, ses)
        self.session_combo.blockSignals(False)
        self.on_vault_session_changed()

    def on_vault_session_changed(self):
        ses = self.session_combo.currentData()
        if not ses:
            self.vault_preview.setPlainText("Chưa có phiên sao lưu nào cho dự án này.")
            return
        lines = [
            f"=== CHI TIẾT PHIÊN SAO LƯU: {ses['session_id']} ===",
            f"Thời gian: {ses['timestamp']}",
            f"Mô tả: {ses['label']}",
            f"Danh sách tệp được tác động ({len(ses.get('patched_files', []))}):"
        ]
        for f in ses.get("patched_files", []):
            lines.append(f"  - {f}")
        self.vault_preview.setPlainText("\n".join(lines))

    def restore_selected_session(self, mode="before"):
        proj_path = self.project_combo.currentData()
        ses = self.session_combo.currentData()
        if not proj_path or not ses:
            return
        file_map = ses.get("files_before" if mode == "before" else "files_after", {})
        if not file_map:
            file_map = ses.get("full_project_snapshot", {})
        if not file_map:
            QMessageBox.warning(self, "Trống", "Phiên này không có dữ liệu tệp để khôi phục.")
            return

        label_mode = "TRƯỚC KHI UPDATE" if mode == "before" else "SAU KHI UPDATE"
        ans = QMessageBox.question(
            self,
            "Xác Nhận Khôi Phục",
            f"Bạn có chắc muốn khôi phục {len(file_map)} tệp của dự án:\n{proj_path}\nvề trạng thái [{label_mode}] của phiên {ses['session_id']}?",
            QMessageBox.Yes | QMessageBox.No
        )
        if ans != QMessageBox.Yes:
            return

        restored = 0
        for rel_p, content in file_map.items():
            _, full_p = self.patcher.safe_resolve_target_path(proj_path, rel_p)
            write_text_file_atomic(full_p, content)
            restored += 1
        QMessageBox.information(self, "Khôi Phục Thành Công", f"Đã khôi phục thành công {restored} tệp về phiên {ses['session_id']} ({label_mode})!")

    def export_session_for_ai(self):
        proj_path = self.project_combo.currentData()
        ses = self.session_combo.currentData()
        if not proj_path or not ses:
            return
        out = [
            "=== HỒ SƠ KHÔI PHỤC NGỮ CẢNH DỰ ÁN CHO AI ===",
            f"Dự án: {proj_path}",
            f"Phiên: {ses['session_id']} ({ses['timestamp']}) - {ses['label']}\n"
        ]
        if os.path.isdir(proj_path):
            out.append(self.patcher.scan_project_ast_map(proj_path))
        out.append("\n=== NỘI DUNG CÁC TỆP ĐÃ SỬA TRONG PHIÊN NÀY ===")
        for rel_p, content in ses.get("files_after", {}).items():
            out.append(f"\n--- FILE: {rel_p} ---\n{content}")
        full_text = "\n".join(out)
        QApplication.clipboard().setText(full_text)
        QMessageBox.information(self, "Đã Copy", "Đã copy Hồ Sơ Ngữ Cảnh Phiên vào Clipboard!")

    def copy_failed_logs(self):
        lines = self.last_validation_logs.splitlines() if self.last_validation_logs else self.log_output.toPlainText().splitlines()
        failed = [ln for ln in lines if ("THẤT BẠI" in ln or "CẢNH BÁO" in ln or "❌" in ln)]
        QApplication.clipboard().setText("\n".join(failed) if failed else "Không có gói lỗi nào.")


def install_global_exception_handler():
    def _handle_exception(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        err_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        try:
            if QApplication.instance():
                QMessageBox.critical(
                    None,
                    "Cảnh Báo Đã Bắt Ngoại Lệ An Toàn (Crash Guard)",
                    f"Công cụ vừa tự động chặn một ngoại lệ để không bị văng ứng dụng:\n\n{err_msg[-900:]}"
                )
        except Exception:
            sys.stderr.write(err_msg)

    sys.excepthook = _handle_exception


def main():
    install_global_exception_handler()
    app = QApplication(sys.argv)
    win = SmartPatcherGUI()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()