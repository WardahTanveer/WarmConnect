
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent
HEALTH_FUNCTION_PATH = BACKEND_ROOT / "functions" / "health"

sys.path.insert(0, str(HEALTH_FUNCTION_PATH))

from app import lambda_handler


class LocalAPIHandler(BaseHTTPRequestHandler):

    def send_response_data(self, response):
        body = response.get("body", "")

        if isinstance(body, str):
            body = body.encode("utf-8")

        self.send_response(response["statusCode"])

        for key, value in response.get("headers", {}).items():
            self.send_header(key, value)

        self.send_header("Content-Length", str(len(body)))
        self.end_headers()

        if body:
            self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            event = {
                "httpMethod": "GET",
                "path": self.path,
                "headers": dict(self.headers),
            }

            response = lambda_handler(event, None)
            self.send_response_data(response)
        else:
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(
                json.dumps({"message": "Route not found"}).encode()
            )

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header(
            "Access-Control-Allow-Origin",
            "http://localhost:3000"
        )
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type,Authorization"
        )
        self.send_header(
            "Access-Control-Allow-Methods",
            "GET,POST,PATCH,OPTIONS"
        )
        self.send_header("Content-Length", "0")
        self.end_headers()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 3001), LocalAPIHandler)

    print("WarmConnect local API is running!")
    print("Health endpoint: http://127.0.0.1:3001/health")
    print("Press CTRL+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping WarmConnect API...")
        server.server_close()
