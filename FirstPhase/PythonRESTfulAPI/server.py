from http.server import HTTPServer, BaseHTTPRequestHandler
import json, os, uuid

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
PORT = 8080

#helpere

def load():
    if not os.path.exists(DATA_FILE):
        save({"items": [], "categories": []})
    with open(DATA_FILE) as f:
        return json.load(f)

def save(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def find(collection, rid):
    return next((x for x in collection if x["id"] == rid), None)


# validare

REQUIRED_FIELDS = {
    "items":      ["name", "price", "quantity", "category"],
    "categories": ["name"]
}

def validate(resource, body):
    for field in REQUIRED_FIELDS[resource]:
        if field not in body:
            return f"Missing field: {field}"
    if resource == "items":
        if not isinstance(body["price"], (int, float)) or body["price"] < 0:
            return "price must be a non-negative number"
        if not isinstance(body["quantity"], int) or body["quantity"] < 0:
            return "quantity must be a non-negative integer"
    return None


# request handler

class Handler(BaseHTTPRequestHandler):

    def _send(self, code, body=None):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        if body is not None:
            self.wfile.write(json.dumps(body, indent=2).encode())

    def _body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return None
        return json.loads(self.rfile.read(length))

    def _route(self):
        parts = [p for p in self.path.split("/") if p]
        resource = parts[0] if parts else None
        rid = parts[1] if len(parts) > 1 else None
        return resource, rid

    # GET /items          → 200 + list of all items
    # GET /items/{id}     → 200 + single item  |  404
    # GET /categories     → 200 + list of all categories
    # GET /categories/{id}→ 200 + single category  |  404

    def do_GET(self):
        res, rid = self._route()
        data = load()

        if res not in data:
            return self._send(404, {"error": "Unknown resource"})

        if rid is None:
            return self._send(200, data[res])

        item = find(data[res], rid)
        if item is None:
            return self._send(404, {"error": "Not found"})
        self._send(200, item)

    # POST /items         → 201 + created item  |  400
    # POST /categories    → 201 + created category  |  400

    def do_POST(self):
        res, rid = self._route()
        data = load()

        if res not in data:
            return self._send(404, {"error": "Unknown resource"})
        if rid is not None:
            return self._send(405, {"error": "POST is only allowed on a collection"})

        body = self._body()
        if not body:
            return self._send(400, {"error": "Request body is required"})

        err = validate(res, body)
        if err:
            return self._send(400, {"error": err})

        body["id"] = uuid.uuid4().hex[:8]
        data[res].append(body)
        save(data)
        self._send(201, body)

    # PUT /items/{id}      → 200 (updated) | 201 (created)  |  400
    # PUT /categories/{id} → 200 (updated) | 201 (created)  |  400

    def do_PUT(self):
        res, rid = self._route()
        data = load()

        if res not in data:
            return self._send(404, {"error": "Unknown resource"})
        if rid is None:
            return self._send(405, {"error": "PUT requires a resource id"})

        body = self._body()
        if not body:
            return self._send(400, {"error": "Request body is required"})

        err = validate(res, body)
        if err:
            return self._send(400, {"error": err})

        body["id"] = rid
        existing = find(data[res], rid)

        if existing:
            data[res] = [body if x["id"] == rid else x for x in data[res]]
            save(data)
            self._send(200, body)
        else:
            data[res].append(body)
            save(data)
            self._send(201, body)

    # DELETE /items        → 204  (delete all items)
    # DELETE /items/{id}   → 204  |  404
    # DELETE /categories   → 204  (delete all categories)
    # DELETE /categories/{id} → 204  |  404

    def do_DELETE(self):
        res, rid = self._route()
        data = load()

        if res not in data:
            return self._send(404, {"error": "Unknown resource"})

        if rid is None:
            data[res] = []
            save(data)
            return self._send(204)

        existing = find(data[res], rid)
        if not existing:
            return self._send(404, {"error": "Not found"})

        data[res] = [x for x in data[res] if x["id"] != rid]
        save(data)
        self._send(204)


if __name__ == "__main__":
    server = HTTPServer(("", PORT), Handler)
    print(f"Server ruleaza http://localhost:{PORT}")
    server.serve_forever()
