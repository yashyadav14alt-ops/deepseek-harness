"""Stdlib localhost OpenAI-compatible mock for smoke tests. Run: python examples/mock_server.py [port]"""
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        try: payload = json.loads(self.rfile.read(length) or b"{}")
        except Exception: payload = {}
        prompt = ""
        try: prompt = str(payload["messages"][-1]["content"])
        except Exception: pass
        low = prompt.lower()
        content = "Hello! How can I help you today?" if "hello" in low else "Hello from the mock server."
        body = json.dumps({"id": "chatcmpl-mock", "object": "chat.completion",
                           "choices": [{"message": {"role": "assistant", "content": content}}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8799
    print(f"mock server on http://127.0.0.1:{port}/chat/completions")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
