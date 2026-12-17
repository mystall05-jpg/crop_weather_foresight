#!/usr/bin/env python3
# Standalone REST API + CLI for crop_weather_foresight
import argparse, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from crop_weather_foresight import Invention

ENGINE = Invention()

class APIHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/invoke":
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        method = payload.get("method", "")
        args = payload.get("args", [])
        if method.startswith("_") or not hasattr(ENGINE, method):
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b'{"error": "invalid method"}')
            return
        result = getattr(ENGINE, method)(*args)
        body = json.dumps({"engine": "crop_weather_foresight", "method": method, "result": result}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    args = ap.parse_args()
    print(f"Serving crop_weather_foresight API on http://127.0.0.1:{args.port}/invoke")
    ThreadingHTTPServer(("0.0.0.0", args.port), APIHandler).serve_forever()
