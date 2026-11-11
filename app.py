import os
import sys
import builtins
import flask
from flask import Flask, request, Response, jsonify, send_file, current_app

# 1. Cấp phát current_app & Response vào builtins toàn cục để KHÔNG BAO GIỜ xảy ra NameError
builtins.current_app = current_app
builtins.Response = Response

# 2. Chống lỗi AssertionError khi có hàm route trùng tên trong Blueprint (Tự động ghi đè hàm mới nhất)
_orig_flask_add_url_rule = Flask.add_url_rule


def _safe_idempotent_add_url_rule(self, rule, endpoint=None, view_func=None, provide_automatic_options=None, **options):
    ep = endpoint or (view_func.__name__ if view_func is not None else None)
    if ep and ep in self.view_functions:
        self.view_functions.pop(ep, None)
    return _orig_flask_add_url_rule(
        self,
        rule,
        endpoint=endpoint,
        view_func=view_func,
        provide_automatic_options=provide_automatic_options,
        **options
    )


Flask.add_url_rule = _safe_idempotent_add_url_rule

from core.server import create_app

app = create_app()

if "services.settings.api" in sys.modules:
    sys.modules["services.settings.api"].current_app = current_app
    sys.modules["services.settings.api"].Response = Response


def _render_root_error_page(status_code=404, custom_detail=""):
    req_path = request.path or "/"
    is_static = req_path.endswith((".js", ".css", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".ico", ".json", ".txt", ".csv", ".woff", ".ttf"))
    if req_path.startswith("/api/") or is_static:
        if req_path.startswith("/api/"):
            return jsonify({
                "ok": False,
                "error": custom_detail or f"Endpoint không tồn tại ({status_code}): {req_path}",
                "status_code": status_code
            }), status_code
        return Response("", status=status_code, mimetype="text/plain")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    err_html_path = os.path.join(base_dir, "core", "error.html")
    safe_path = req_path.replace('"', "&quot;").replace("<", "&lt;")

    if os.path.isfile(err_html_path):
        try:
            with open(err_html_path, "r", encoding="utf-8", errors="ignore") as ef:
                err_html = ef.read()
            inject_script = f'<script>window.__NVX_ERROR_CODE={status_code};window.__NVX_ERROR_PATH="{safe_path}";</script>'
            if "</head>" in err_html:
                err_html = err_html.replace("</head>", inject_script + "\n</head>", 1)
            else:
                err_html = inject_script + err_html
            resp = Response(err_html, status=status_code, mimetype="text/html")
            resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            return resp
        except Exception:
            pass

    fallback_html = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="UTF-8"><title>Lỗi {status_code} - Không tìm thấy liên kết</title>
<link rel="icon" type="image/png" href="/assets/icons/icon.png">
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<link rel="stylesheet" href="/core/global.css"></head>
<body class="bg-dark text-light"><main class="container py-5 text-center">
<span class="badge bg-warning text-dark mb-2">MÃ NGOẠI LỆ HTTP {status_code}</span>
<h2 class="fw-bold text-nvidia mb-2">Liên kết [{safe_path}] không tồn tại!</h2>
<p class="text-light opacity-75 mb-4">{custom_detail or 'Đường dẫn bạn vừa nhập không đúng hoặc đã được chuyển sang địa chỉ mới.'}</p>
<a href="/services/home/index.html" class="btn btn-nvidia fw-bold px-4 py-2">🏠 Quay Về Trang Chủ</a>
</main></body></html>"""
    return Response(fallback_html, status=status_code, mimetype="text/html")


if "services.settings.api" in sys.modules:
    sys.modules["services.settings.api"]._build_pretty_error_response = _render_root_error_page


@app.errorhandler(404)
def root_handle_404(err):
    return _render_root_error_page(404)


@app.errorhandler(403)
def root_handle_403(err):
    return _render_root_error_page(403)


@app.errorhandler(500)
def root_handle_500(err):
    return _render_root_error_page(500)


_orig_wsgi_app = app.wsgi_app


def _no_cache_304_wsgi_middleware(environ, start_response):
    environ.pop("HTTP_IF_NONE_MATCH", None)
    environ.pop("HTTP_IF_MODIFIED_SINCE", None)
    return _orig_wsgi_app(environ, start_response)


app.wsgi_app = _no_cache_304_wsgi_middleware

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print("=" * 66, flush=True)
    print(f"🚀 NVIDIA STORE SERVER (MULTI-THREADED) ĐANG CHẠY TẠI: http://127.0.0.1:{port}", flush=True)
    print("=" * 66, flush=True)
    app.run(host="0.0.0.0", port=port, debug=True, threaded=True)
