"""Controlled sample application; serves only demo endpoints."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s demo-order-api %(message)s")
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=="/health":
            status,body=200,{"status":"healthy"}
        elif self.path=="/failure":
            # Intentionally exercise an exception in this isolated demo service.
            try: raise ConnectionError("DEMO: order database connection refused")
            except ConnectionError:
                logging.exception("Controlled demo order failure")
                status,body=503,{"status":"unavailable","scenario":"controlled demo"}
        else: status,body=404,{"detail":"Try /health or /failure"}
        raw=json.dumps(body).encode()
        self.send_response(status); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(raw))); self.end_headers(); self.wfile.write(raw)
ThreadingHTTPServer(("0.0.0.0",8091),Handler).serve_forever()
