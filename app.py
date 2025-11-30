import os
import json
import uuid
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
import cgi
import io

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCT_PATH = os.path.join(BASE_DIR, "database", "product.json")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")


def load_products():
    if not os.path.exists(PRODUCT_PATH):
        return []
    with open(PRODUCT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


PRODUCTS = load_products()


def products_for_skin(skin_type: str):
    skin_type = (skin_type or "").lower().strip()
    if not skin_type:
        return []

    matched = [
        p for p in PRODUCTS
        if p.get("skin_type", "").lower() == skin_type
        or skin_type in [s.strip().lower() for s in p.get("skin_type", "").split(",")]
    ]
    return matched


def basic_issues_and_routine(skin_type: str):
    skin_type = (skin_type or "unknown").lower()

    issues_map = {
        "oily": ["excess sebum", "acne / breakouts", "enlarged pores"],
        "dry": ["flakiness", "tight feeling", "dull texture"],
        "combination": ["oily T-zone", "dry cheeks", "occasional breakouts"],
        "normal": ["balanced oil", "smooth texture"],
        "sensitive": ["redness", "irritation", "itching / burning"],
        "unknown": ["not clearly detected"]
    }

    routine_map = {
        "oily": {
            "morning": [
                "Cleanser: gentle foaming or gel cleanser",
                "Treatment: salicylic acid / niacinamide serum",
                "Moisturizer: lightweight, oil-free gel",
                "Sunscreen: matte finish SPF 50"
            ],
            "night": [
                "Double cleanse: oil-free makeup remover + gel cleanser",
                "Treatment: BHA or niacinamide (2–3x/week)",
                "Spot treatment: acne gel on active pimples",
                "Moisturizer: non-comedogenic night gel"
            ]
        },
        "dry": {
            "morning": [
                "Cleanser: hydrating, cream-based cleanser",
                "Treatment: hydrating serum with hyaluronic acid",
                "Moisturizer: rich cream with ceramides",
                "Sunscreen: moisturizing SPF 50"
            ],
            "night": [
                "Cleanser: gentle, non-stripping cleanser",
                "Treatment: barrier repair serum",
                "Moisturizer: thick night cream / sleeping mask",
                "Optional: facial oil as last step"
            ]
        },
        "combination": {
            "morning": [
                "Cleanser: gentle gel cleanser",
                "Treatment: niacinamide serum for T-zone",
                "Moisturizer: light lotion (avoid heavy on T-zone)",
                "Sunscreen: SPF 50, non-greasy"
            ],
            "night": [
                "Cleanser: mild foaming cleanser",
                "Treatment: exfoliating serum 1–2x/week",
                "Moisturizer: richer cream only on dry areas"
            ]
        },
        "normal": {
            "morning": [
                "Cleanser: mild, pH-balanced cleanser",
                "Treatment: antioxidant serum (vitamin C)",
                "Moisturizer: lightweight cream",
                "Sunscreen: broad spectrum SPF 50"
            ],
            "night": [
                "Cleanser: gentle cleanser",
                "Treatment: hydrating or repairing serum",
                "Moisturizer: nourishing night cream"
            ]
        },
        "sensitive": {
            "morning": [
                "Cleanser: fragrance-free, very gentle cleanser",
                "Treatment: calming serum (centella / allantoin)",
                "Moisturizer: simple, barrier-repair cream",
                "Sunscreen: mineral / physical SPF 50"
            ],
            "night": [
                "Cleanser: non-foaming, no exfoliants",
                "Treatment: soothing serum (no strong actives)",
                "Moisturizer: thick cream for barrier protection"
            ]
        },
        "unknown": {
            "morning": [
                "Cleanser: gentle, pH-balanced cleanser",
                "Moisturizer: basic, fragrance-free cream",
                "Sunscreen: SPF 50 everyday"
            ],
            "night": [
                "Cleanser: same gentle cleanser",
                "Moisturizer: hydrating night cream"
            ]
        }
    }

    return {
        "issues": issues_map.get(skin_type, issues_map["unknown"]),
        "routine": routine_map.get(skin_type, routine_map["unknown"])
    }


class SkinifyHandler(BaseHTTPRequestHandler):
    def _set_headers(self, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    # ---------- GET ----------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if path == "/":
            self._set_headers()
            response = {"message": "Skinify backend running (NO Flask, NO pip needed)"}
            self.wfile.write(json.dumps(response).encode("utf-8"))

        elif path == "/recommend":
            skin_type = query.get("skin_type", [""])[0].lower().strip()

            if not skin_type:
                self._set_headers(status=400)
                self.wfile.write(json.dumps(
                    {"error": "skin_type query parameter is required"}
                ).encode("utf-8"))
                return

            matched = products_for_skin(skin_type)

            self._set_headers()
            response = {
                "skin_type": skin_type,
                "count": len(matched),
                "products": matched
            }
            self.wfile.write(json.dumps(response).encode("utf-8"))

        else:
            self._set_headers(status=404)
            self.wfile.write(json.dumps({"error": "Not found"}).encode("utf-8"))

    # ---------- POST ----------
    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/analyze":
            try:
                self.handle_analyze()
            except Exception as e:
                # if something goes wrong, return a 500 with error text
                self._set_headers(status=500)
                self.wfile.write(json.dumps(
                    {"error": "Internal server error in /analyze", "detail": str(e)}
                ).encode("utf-8"))
        else:
            self._set_headers(status=404)
            self.wfile.write(json.dumps({"error": "Not found"}).encode("utf-8"))

    def handle_analyze(self):
        content_type = self.headers.get("Content-Type", "")

        if not content_type.startswith("multipart/form-data"):
            self._set_headers(status=400)
            self.wfile.write(json.dumps(
                {"error": "Content-Type must be multipart/form-data"}
            ).encode("utf-8"))
            return

        # Read the raw body based on Content-Length
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0

        if length <= 0:
            self._set_headers(status=400)
            self.wfile.write(json.dumps(
                {"error": "Missing or invalid Content-Length"}
            ).encode("utf-8"))
            return

        raw_body = self.rfile.read(length)
        fp = io.BytesIO(raw_body)

        environ = {
            "REQUEST_METHOD": "POST",
            "CONTENT_TYPE": content_type,
            "CONTENT_LENGTH": str(length),
        }

        form = cgi.FieldStorage(
            fp=fp,
            headers=self.headers,
            environ=environ,
            keep_blank_values=True
        )

        if "image" not in form:
            self._set_headers(status=400)
            self.wfile.write(json.dumps(
                {"error": "No 'image' field found in form-data"}
            ).encode("utf-8"))
            return

        file_item = form["image"]

        if not getattr(file_item, "file", None):
            self._set_headers(status=400)
            self.wfile.write(json.dumps(
                {"error": "Uploaded file is invalid"}
            ).encode("utf-8"))
            return

        os.makedirs(UPLOAD_DIR, exist_ok=True)
        file_data = file_item.file.read()
        if not file_data:
            self._set_headers(status=400)
            self.wfile.write(json.dumps(
                {"error": "Uploaded file is empty"}
            ).encode("utf-8"))
            return

        original_name = file_item.filename or "upload"
        ext = os.path.splitext(original_name)[1] or ".img"
        safe_ext = ext[:5]
        filename = f"{uuid.uuid4().hex}{safe_ext}"
        save_path = os.path.join(UPLOAD_DIR, filename)

        with open(save_path, "wb") as f:
            f.write(file_data)

        file_size = len(file_data)

        # Very simple "analysis" based on file size (demo only)
        if file_size < 80 * 1024:
            skin_type = "dry"
        elif file_size < 160 * 1024:
            skin_type = "normal"
        elif file_size < 300 * 1024:
            skin_type = "combination"
        elif file_size < 600 * 1024:
            skin_type = "oily"
        else:
            skin_type = "sensitive"

        details = basic_issues_and_routine(skin_type)
        issues = details["issues"]
        routine = details["routine"]
        matched_products = products_for_skin(skin_type)

        self._set_headers()
        response = {
            "skin_type": skin_type,
            "issues": issues,
            "routine": routine,
            "products": matched_products,
            "debug": {
                "file_size_bytes": file_size,
                "saved_as": filename
            }
        }
        self.wfile.write(json.dumps(response).encode("utf-8"))

    # Silence default logging
    def log_message(self, format, *args):
        return


def run_server():
    server = HTTPServer(("localhost", 5000), SkinifyHandler)
    print("===================================")
    print("   Skinify Backend Running")
    print("   http://localhost:5000/")
    print("   GET  /recommend?skin_type=oily")
    print("   POST /analyze  (multipart/form-data with 'image')")
    print("===================================")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
