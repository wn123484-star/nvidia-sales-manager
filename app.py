import os
import sys
import socket
from core.server import create_app

app = create_app()
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

_orig_wsgi_app = app.wsgi_app


def _no_cache_304_wsgi_middleware(environ, start_response):
    path_info = environ.get("PATH_INFO", "")
    if path_info.endswith((".html", ".css", ".js", ".png", ".svg", ".ico")):
        environ.pop("HTTP_IF_NONE_MATCH", None)
        environ.pop("HTTP_IF_MODIFIED_SINCE", None)
    return _orig_wsgi_app(environ, start_response)


app.wsgi_app = _no_cache_304_wsgi_middleware


def find_available_port(preferred_port=8000):
    for p in range(preferred_port, preferred_port + 30):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    return preferred_port


if __name__ == "__main__":
    req_port = int(os.environ.get("PORT", 8000))
    for idx, arg in enumerate(sys.argv):
        if arg in ("--port", "-p") and idx + 1 < len(sys.argv):
            try:
                req_port = int(sys.argv[idx + 1])
            except Exception:
                pass

    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        active_port = int(os.environ.get("NVX_ACTIVE_PORT", req_port))
    else:
        active_port = find_available_port(req_port)
        os.environ["NVX_ACTIVE_PORT"] = str(active_port)
        port_msg = f" (Đã tự động đổi từ cổng bận {req_port} sang {active_port})" if active_port != req_port else ""
        print("==================================================================", flush=True)
        print(f"🚀 NVIDIA STORE SERVER (MULTI-THREADED) ĐANG CHẠY TẠI: http://127.0.0.1:{active_port}{port_msg}", flush=True)
        print("==================================================================", flush=True)

    app.run(host="0.0.0.0", port=active_port, debug=True, threaded=True)
