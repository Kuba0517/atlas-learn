"""Run with python3 -B -m unittest. All databases are temporary."""
from datetime import date, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import atlas
import dashboard


class Practice(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "profile"
        self.today = date(2026, 1, 1)

    def cli(self, *args):
        return atlas.run(list(map(str, args)), self.home, self.today)

    def snapshot(self):
        return dashboard.snapshot(self.home, self.today)["lessons"]

    def schedule(self, goal):
        row = self.cli("start", goal, "First?", "--concepts", "One", "Two", "Three")
        for question in ("Why?", "Elsewhere?", "Cold question?"):
            row = self.cli("answer", row["turn"], "pass", "Earlier evidence", question)
        return row

    def test_waiting(self):
        self.assertEqual(self.cli("next"), {"state": "empty"})
        self.assertEqual(self.cli("chat"), {"state": "empty"})
        first = self.schedule("Earlier")
        self.today += timedelta(days=1)
        self.schedule("Later")
        self.assertEqual(self.cli("next"), {"state": "waiting", "due": first["due"]})
        view = dashboard.snapshot(self.home, self.today)
        self.assertEqual(view["ready"], [])
        self.assertEqual(view["next_due"], first["due"])
        self.assertTrue(all(item["question"] is None for item in view["lessons"]))
        self.assertEqual(self.cli("chat"), self.cli("next"))

    def test_cold_review(self):
        row = self.schedule("Hidden title")
        self.today += timedelta(days=2)
        expected = dict(id=row["id"], turn=row["turn"], phase="review-1",
                        due=str(self.today), question="Cold question?")
        for command in [("review",), ("resume",), ("resume", row["id"]), ("next",)]:
            self.assertEqual(self.cli(*command), expected)
        self.assertEqual(len(self.snapshot()[0]["attempts"]), 3)

    def test_practice_order(self):
        third = self.schedule("Longer interval")
        self.today += timedelta(days=2)
        third = self.cli("answer", third["turn"], "pass", "Recalled", "Later?")
        first = self.schedule("First")
        second = self.schedule("Second")
        self.today += timedelta(days=8)
        older = self.cli("demo")
        newer = self.cli("start", "New", "Newest question?")
        self.assertEqual(self.cli("resume"), newer)
        with patch("builtins.input", return_value=""), patch("builtins.print") as output:
            self.assertEqual(self.cli("chat"), self.cli("next"))
            self.assertIn("Cold question?", output.call_args.args[0])
            self.assertNotIn("Earlier evidence", output.call_args.args[0])
        for row in (first, second, third):
            view = dashboard.snapshot(self.home, self.today)
            self.assertEqual(view["ready"][0], self.cli("next")["id"])
            self.assertEqual(self.cli("next")["turn"], row["turn"])
            self.cli("answer", row["turn"], "retry", "Missed", "Again?")
        self.assertEqual(dashboard.snapshot(self.home, self.today)["ready"], [newer["id"], older["id"]])
        self.assertEqual(self.cli("next"), newer)
        self.assertEqual(self.cli("resume", older["id"]), older)

    def test_isolation(self):
        with self.assertRaises(ValueError):
            atlas.validate_home(Path.cwd() / "data")
        (self.root / ".git").mkdir()
        with self.assertRaises(ValueError):
            self.cli("demo")
        self.assertFalse(self.home.exists())
        (self.root / ".git").rmdir()
        row = self.cli("demo")
        self.assertEqual(self.cli("resume", row["id"]), row)
        self.assertEqual(atlas.run(["status"], self.root/"other", self.today), [])
        self.assertEqual(self.cli("resume"), row)

    def test_files(self):
        if atlas.os.name != "posix":
            self.skipTest("POSIX mode checks")
        self.cli("demo")
        self.assertEqual(self.home.stat().st_mode & 0o077, 0)
        db = self.home / "practice.sqlite3"
        self.assertEqual(db.stat().st_mode & 0o077, 0)
        db.rename(self.root / "elsewhere")
        db.symlink_to(self.root / "elsewhere")
        with self.assertRaises(ValueError):
            self.cli("status")
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_handoff(self):
        row = self.cli("start", "Retries", "First attempt?", "--concepts", "Timeout", "Idempotency", "HTTP",
                       "--related", "Clocks", "Replay", "Backoff")
        self.assertEqual(self.cli("resume")["concepts"]["explain"], "Idempotency")
        again = self.cli("answer", row["turn"], "retry", "Missed a write", "New order?")
        with self.assertRaisesRegex(ValueError, "stale"):
            self.cli("answer", row["turn"], "pass", "late", "Incorrect turn?")
        self.assertEqual(again["phase"], "predict")
        new = self.cli("answer", again["turn"], "pass", "Found duplicate", "Second?")
        self.assertEqual(new["phase"], "explain")
        self.cli("demo")
        self.assertEqual(new, self.cli("resume", row["id"]))
        current = self.snapshot()[1]
        self.assertEqual(current["concepts"][1], ("Idempotency", "Replay"))
        self.assertEqual(current["question"], "Second?")
        self.assertEqual([a["passed"] for a in current["attempts"]], [False, True])
        self.assertEqual(current["attempts"][0]["question"], "First attempt?")

    def test_review(self):
        row = self.cli("demo")
        with self.assertRaises(ValueError):
            self.cli("answer", row["turn"], "pass", "Missing next question")
        for phase in ("predict", "explain", "transfer"):
            self.assertEqual(row["phase"], phase)
            row = self.cli("answer", row["turn"], "pass", "Explanation", "Next scenario?")
        for days, result in [(2, "pass"), (7, "retry"), (2, "pass"), (7, "pass"), (21, "pass")]:
            self.assertIsNone(self.snapshot()[0]["question"])
            self.assertIsNone(self.cli("review"))
            self.assertEqual(row["due"], str(self.today + timedelta(days=days)))
            with self.assertRaises(ValueError):
                self.cli("answer", row["turn"], "pass", "Early", "New question?")
            self.today += timedelta(days=days)
            self.assertEqual(self.cli("review")["question"], "Next scenario?")
            row = self.cli("answer", row["turn"], result, "Attempted recall", "Next scenario?")
            self.assertEqual(self.snapshot()[0]["attempts"][-1]["passed"], result == "pass")
        self.assertEqual(row["phase"], "complete")
        self.assertIsNone(self.cli("resume"))
        self.assertEqual(self.cli("next"), {"state": "complete"})
        self.assertEqual(self.cli("chat"), self.cli("next"))

    def test_chat(self):
        quiet = patch("builtins.print")
        quiet.start()
        self.addCleanup(quiet.stop)
        first = self.cli("demo")
        with patch("builtins.input", return_value='{"turn":2,"result":"pass","evidence":"ok","question":"New?"}'):
            with self.assertRaises(ValueError):
                self.cli("chat")
        reply = '{"turn":1,"result":"pass","evidence":"ok","question":"New?"}'
        with patch("builtins.input", side_effect=[reply, "no"]):
            self.cli("chat")
        self.assertEqual(self.cli("resume"), first)
        with patch("builtins.input", side_effect=[reply, "yes"]):
            self.cli("chat")
        self.assertEqual(self.cli("resume")["question"], "New?")

    def test_prediction_guard(self):
        lesson = self.cli("lab")
        turn = lesson["turn"]
        self.assertEqual(self.cli("resume", lesson["id"]), lesson)
        self.assertEqual(self.cli("next")["prediction"], {"batch": 2})
        self.assertNotIn("check", lesson)
        self.assertEqual(dashboard.snapshot(self.home, self.today)["lab"]["checks"], [])
        for args in [("answer", turn, "pass", "Tutor override", "Why?"),
                     ("answer", turn, "retry", "Skip", "Replacement?"),
                     ("predict", turn, -1, 2), ("predict", turn, 2, 100),
                     ("trace", turn)]:
            with self.assertRaises(ValueError):
                self.cli(*args)
        self.assertEqual(self.cli("lab"), lesson)
        regular = self.cli("demo")
        with self.assertRaises(ValueError):
            self.cli("predict", regular["turn"], 2, 3)
        result = self.cli("predict", turn, 2, 2)
        self.assertEqual(result["phase"], "predict")
        self.assertFalse(result["check"]["passed"])
        self.assertEqual(result["prediction"]["batch"], 3)
        with self.assertRaisesRegex(ValueError, "stale"):
            self.cli("predict", turn, 2, 3)
        self.assertEqual(self.cli("resume", regular["id"]), regular)
        self.assertEqual(len(self.snapshot()[0]["attempts"]), 1)

    def test_prediction_and_explanation(self):
        first = self.cli("lab")
        miss = self.cli("predict", first["turn"], 1, 3)
        hit = self.cli("predict", miss["turn"], 3, 4)
        self.assertEqual(hit["phase"], "explain")
        self.assertTrue(hit["check"]["passed"])
        self.assertEqual(hit["check"], self.cli("trace"))
        for batch, record in [(2, miss), (3, hit)]:
            check = record["check"]
            trace = self.cli("trace", check["turn"])
            self.assertEqual(trace, check)
            a, b = trace["runs"]
            self.assertEqual([a["actual"], b["actual"]], [batch, batch+1])
            self.assertEqual([e["message"] for e in a["events"]], list(range(1, batch+1)))
            self.assertEqual(b["events"][-1]["message"], 1)
            self.assertFalse(b["events"][0]["ack"])
            self.assertEqual(a["events"][0]["queue"], list(range(2, batch+1)))
            self.assertEqual(b["events"][0]["queue"], list(range(2, batch+1)) + [1])
            self.assertEqual(b["events"][-1]["queue"], [])
            for left, right in zip(a["events"][1:], b["events"][1:-1]):
                self.assertEqual(left["message"], right["message"])
                self.assertEqual(left["queue"] + [1], right["queue"])
            self.assertEqual([e["writes"] for e in b["events"]], list(range(1, batch+2)))
        retry = self.cli("answer", hit["turn"], "retry", "Guessed", "Why again?")
        self.assertEqual(retry["phase"], "explain")
        transfer = self.cli("answer", retry["turn"], "pass", "Found cause", "Elsewhere?")
        self.assertEqual(transfer["phase"], "transfer")
        scheduled = self.cli("answer", transfer["turn"], "pass", "Applied", "Cold?")
        self.assertEqual(self.cli("lab"), scheduled)
        view = dashboard.snapshot(self.home, self.today)
        self.assertEqual(view["lab"]["checks"], [miss["check"], hit["check"]])
        self.assertEqual([a["passed"] for a in view["lessons"][0]["attempts"]],
                         [False, True, False, True, True])
        self.assertEqual(self.cli("trace", first["turn"])["runs"][0]["predicted"], 1)
        self.today += timedelta(days=2)
        self.assertEqual(self.cli("next")["question"], "Cold?")
        self.assertNotIn("check", self.cli("next"))

    def test_lab_chat(self):
        initial = self.cli("lab")
        with patch("builtins.input", return_value=""):
            self.assertEqual(self.cli("chat"), initial)
        with patch("builtins.input", side_effect=["2 3", "no"]):
            self.assertEqual(self.cli("chat"), initial)
        with patch("builtins.input", side_effect=["2 3", "yes"]):
            checked = self.cli("chat")
        self.assertEqual(checked["check"], self.cli("trace"))
        self.assertEqual(self.cli("lab")["phase"], "explain")

    def test_adapters(self):
        self.assertEqual(Path(".agents/skills/learn/SKILL.md").read_bytes(),
                         Path(".claude/skills/learn/SKILL.md").read_bytes())


class Releases(unittest.TestCase):
    def test_check(self):
        import io
        import updates
        with patch("urllib.request.urlopen", return_value=io.BytesIO(b'{"tag_name":"v9.0.0"}')) as fetch:
            with patch("builtins.print") as message:
                updates.check()
                self.assertIn("Update available", message.call_args.args[0])
            fetch.assert_called_once_with("https://api.github.com/repos/Kuba0517/atlas-learn/releases/latest", timeout=10)
        with self.assertRaises(ValueError):
            updates.version("1.2.3/other")

    def test_dashboard_privacy(self):
        import http.client
        import threading
        from http.server import ThreadingHTTPServer
        with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), dashboard.Handler) as server:
            server.home = Path(tmp) / "store"
            server.auth = b"Bearer test"
            thread = threading.Thread(target=server.serve_forever, args=(.02,))
            thread.start()
            try:
                for headers, expected in [({},403), ({"Authorization":"Bearer wrong"},403),
                        ({"Authorization":"Bearer test","Host":"example.org"},403),
                        ({"Authorization":"Bearer test"},200)]:
                    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
                    connection.request("GET", "/progress", headers=headers)
                    response = connection.getresponse()
                    self.assertEqual(response.status, expected)
                    response.read()
                    connection.close()
                self.assertFalse(server.home.exists())
                def submit(body='{"turn":1,"a":2,"b":3}', **headers):
                    base = {"Authorization": "Bearer test", "Origin": f"http://127.0.0.1:{server.server_port}",
                            "Content-Type": "application/json"}
                    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
                    connection.request("POST", "/predict", body, {**base, **headers})
                    response = connection.getresponse()
                    response.read()
                    connection.close()
                    return response.status

                self.assertEqual(submit(), 403)
                self.assertFalse(server.home.exists())
                server.lab = True
                initial = atlas.run(["lab"], server.home, date.today())
                self.assertEqual(submit(Origin="https://example.org"), 403)
                self.assertEqual(submit(Authorization="Bearer invalid"), 403)
                self.assertEqual(submit(Host="example.org"), 403)
                self.assertEqual(submit(**{"Content-Type":"text/plain"}), 400)
                for body in ['{}', '{"turn":1,"a":true,"b":3}', '{"turn":1,"a":-1,"b":3}',
                             '{"turn":1,"a":2,"b":3,"result":"pass"}', 'x' * 200]:
                    self.assertEqual(submit(body), 400)
                self.assertEqual(atlas.run(["lab"], server.home, date.today()), initial)
                self.assertEqual(submit(), 204)
                self.assertEqual(submit(), 409)
                self.assertEqual(atlas.run(["lab"], server.home, date.today())["phase"], "explain")
            finally:
                server.shutdown()
                thread.join()
