"""Local practice dashboard. Only --lab accepts prediction submissions."""
import argparse
from contextlib import closing
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sqlite3
import sys

import delivery
from atlas import DEMO, DEMO_CONCEPTS, INTERVALS, PRACTICE, data_home, practice_plan, run, validate_home

WEB = Path(__file__).resolve().parent / "web"
ASSETS = {"/": ("index.html", "text/html"), "/map.css": ("map.css", "text/css"),
          "/map.js": ("map.js", "text/javascript")}


def snapshot(home, today):
    result = dict(today=str(today), intervals=INTERVALS, lessons=[], ready=[], next_due=None)
    path = validate_home(home)
    if not path.exists():
        return result
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        if delivery.installed(db):
            history = db.execute("SELECT id, batch, result FROM delivery JOIN turns USING(turn) ORDER BY turn").fetchall()
            if history:
                last = history[-1]
                result["lab"] = dict(id=last["id"], batch=None if last["result"] else last["batch"],
                                     checks=[json.loads(r["result"]) for r in history if r["result"]])
        concepts = {}
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='concepts'").fetchone():
            for row in db.execute("SELECT * FROM concepts ORDER BY step"):
                concepts.setdefault(row["id"], []).append((row["name"], row["related"]))
        rows = db.execute("SELECT * FROM lessons JOIN turns USING (id) ORDER BY id, turn")
        previous = None
        for row in rows:
            key = row["id"]
            if previous is None or previous["id"] != key:
                demo = row["goal"] == DEMO[0]
                labels = DEMO_CONCEPTS if demo else concepts.get(key)
                item = dict(id=key, goal=row["goal"], demo=demo, named=bool(labels), attempts=[],
                            concepts=labels or [(name.title(), None) for name in PRACTICE])
                result["lessons"].append(item)
            else:
                # The next row contains the assessment of the preceding question.
                item["attempts"].append(dict(step=previous["step"], date=row["recorded"],
                    passed=row["step"] > previous["step"], question=previous["question"],
                    evidence=row["evidence"], turn=row["turn"]))
            item.update(step=row["step"], turn=row["turn"], due=row["due"],
                        question=row["question"] if not row["due"] or row["due"] <= str(today) else None)
            previous = row
    result["lessons"].sort(key=lambda lesson: lesson["turn"], reverse=True)
    result.update(practice_plan(result["lessons"], today))
    return result


class Handler(BaseHTTPRequestHandler):
    def authorized(self):
        supplied = self.headers.get("Authorization", "").encode("latin1")
        return secrets.compare_digest(supplied, self.server.auth)

    def local_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_POST(self):
        if (self.path != "/predict" or not getattr(self.server, "lab", False)
                or not self.local_host() or not self.authorized()
                or self.headers.get("Origin") != "http://" + self.headers["Host"]):
            return self.send_error(403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if (not 0 < length <= 128 or self.headers.get("Transfer-Encoding")
                    or self.headers.get("Content-Type") != "application/json"):
                return self.send_error(400)
            body = json.loads(self.rfile.read(length))
            if (not isinstance(body, dict) or set(body) != {"turn", "a", "b"}
                    or any(type(n) is not int for n in body.values())
                    or not 0 < body["turn"] < 2**63 or not 0 <= body["a"] <= 99 or not 0 <= body["b"] <= 99):
                return self.send_error(400)
        except ValueError:
            return self.send_error(400)
        try:
            run(["predict", str(body["turn"]), str(body["a"]), str(body["b"])],
                self.server.home, date.today())
        except ValueError:
            return self.send_error(409)
        except (OSError, sqlite3.Error):
            return self.send_error(503)
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        if not self.local_host():
            return self.send_error(403)
        if self.path == "/progress":
            if not self.authorized():
                return self.send_error(403)
            try:
                view = snapshot(self.server.home, date.today())
                view["interactive"] = getattr(self.server, "lab", False)
                content = json.dumps(view).encode()
            except (OSError, ValueError, sqlite3.Error):
                return self.send_error(503, "Practice record unavailable")
            mime = "application/json"
        elif self.path in ASSETS:
            name, mime = ASSETS[self.path]
            content = (WEB / name).read_bytes()
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", action="store_true", help="open the delivery lab and accept predictions")
    args = parser.parse_args()
    try:
        home = data_home()
        validate_home(home)
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            server.home = home
            server.lab = args.lab
            if args.lab:
                run(["lab"], home, date.today())
            key = secrets.token_urlsafe(32)
            server.auth = ("Bearer " + key).encode()
            print("Private local link. Keep it in this browser and stop with Ctrl+C.", flush=True)
            print(f"http://127.0.0.1:{server.server_port}/#{key}", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError, sqlite3.Error) as exc:
        sys.exit(str(exc))
