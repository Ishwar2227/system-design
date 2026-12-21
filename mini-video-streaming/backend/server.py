"""
Mini Video Streaming Origin Server
----------------------------------
A lightweight Python HTTP server that serves:
  1. Frontend UI files from ./frontend/ (at /, /style.css, /player.js)
  2. HLS playlists (.m3u8) and video segments (.ts) from ./output/

Includes proper HLS MIME types, directory-traversal protection,
clean 404/400/405 error handling, and request logging so you can
observe every playlist and segment request in real time.
"""

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse
import mimetypes
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
OUTPUT_DIR = BASE_DIR / "output"

HOST = "127.0.0.1"
PORT = 8000

# Explicit MIME types required for HLS and modern web assets
CUSTOM_MIME_TYPES = {
    ".m3u8": "application/vnd.apple.mpegurl",
    ".ts": "video/mp2t",
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}


def get_mime_type(file_path: Path) -> str:
    ext = file_path.suffix.lower()
    if ext in CUSTOM_MIME_TYPES:
        return CUSTOM_MIME_TYPES[ext]
    guessed, _ = mimetypes.guess_type(str(file_path))
    return guessed or "application/octet-stream"


class HLSStreamingHandler(BaseHTTPRequestHandler):
    """HTTP handler acting as a local Origin Server for HLS streaming."""

    server_version = "MiniHLSOrigin/1.0"

    def end_headers(self) -> None:
        # Allow local testing and prevent stale disk caching during throttling experiments
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def do_HEAD(self) -> None:
        self._serve_request(send_body=False)

    def do_GET(self) -> None:
        self._serve_request(send_body=True)

    def do_POST(self) -> None:
        self._send_error_json(HTTPStatus.METHOD_NOT_ALLOWED, "Only GET/HEAD requests are supported.")

    def _resolve_target(self, url_path: str) -> tuple[Path | None, str | None]:
        """
        Map incoming URL path safely to a file inside ./frontend or ./output.
        Returns (resolved_path, error_message).
        """
        clean_path = unquote(urlparse(url_path).path)

        # Reject suspicious null bytes or backslashes
        if "\x00" in clean_path or "\\" in clean_path:
            return None, "Invalid characters in request path."

        if clean_path == "/" or clean_path == "/index.html":
            root = FRONTEND_DIR
            relative = "index.html"
        elif clean_path.startswith("/output/"):
            root = OUTPUT_DIR
            relative = clean_path[len("/output/"):]
        else:
            root = FRONTEND_DIR
            relative = clean_path.lstrip("/")

        if not relative:
            return None, "Missing file path."

        try:
            candidate = (root / relative).resolve()
            root_resolved = root.resolve()
            # Prevent directory traversal (e.g., /output/../../server.py)
            candidate.relative_to(root_resolved)
        except ValueError:
            return None, "Forbidden path traversal attempt."

        return candidate, None

    def _serve_request(self, send_body: bool) -> None:
        target, error_msg = self._resolve_target(self.path)

        if error_msg:
            status = HTTPStatus.FORBIDDEN if "Forbidden" in error_msg else HTTPStatus.BAD_REQUEST
            self._send_error_json(status, error_msg)
            return

        if target is None or not target.exists() or not target.is_file():
            self._send_error_json(HTTPStatus.NOT_FOUND, f"File not found: {self.path}")
            return

        mime_type = get_mime_type(target)
        file_size = target.stat().st_size

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime_type)
        self.send_header("Content-Length", str(file_size))
        self.end_headers()

        if send_body:
            with target.open("rb") as f:
                while chunk := f.read(64 * 1024):
                    try:
                        self.wfile.write(chunk)
                    except (BrokenPipeError, ConnectionResetError):
                        # Browser canceled range/segment request during quality switch
                        break

    def _send_error_json(self, status: HTTPStatus, message: str) -> None:
        body = f'{{"error": "{message}", "status": {status.value}}}\n'.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        # Clean, readable server log showing status and requested path
        print(f"[ORIGIN] {self.address_string()} - {format % args}")


def main() -> None:
    if not FRONTEND_DIR.exists():
        print(f"[ERROR] Frontend directory not found: {FRONTEND_DIR}")
        sys.exit(1)

    if not (OUTPUT_DIR / "master.m3u8").exists():
        print("[WARNING] output/master.m3u8 not found yet.")
        print("Run 'python scripts/process_video.py' first before playing video.")

    server = ThreadingHTTPServer((HOST, PORT), HLSStreamingHandler)
    print("============================================================")
    print("  Mini HLS Origin Server running!")
    print(f"  Open in browser : http://{HOST}:{PORT}")
    print(f"  Master playlist : http://{HOST}:{PORT}/output/master.m3u8")
    print("  Press Ctrl+C to stop.")
    print("============================================================")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[ORIGIN] Shutting down server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
