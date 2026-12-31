import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import app
from import_page import extract

class DeskTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db=patch.object(app,"DATABASE",Path(tmp.name)/"test.sqlite3")
        db.start()
        self.addCleanup(db.stop)
        self.client=TestClient(app.app).__enter__()
        self.addCleanup(self.client.__exit__,None,None,None)
        self.sample=json.loads((app.ROOT/"static/examples.json").read_text())[0]

    def test_offline_queue_and_resume(self):
        calls=[]
        def simulated(stage,snapshot,prior):
            calls.append(stage)
            if len(calls)==2:
                raise ConnectionError("Ollama unavailable")
            return ({"score":75} if stage=="Qualification" else {"answer":"test fixture"}), {"endpoint":"test double"}
        with patch.object(app.engine,"generate",simulated):
            ident=self.client.post("/api/jobs",json=self.sample).json()["id"]
            url=f"/api/jobs/{ident}"
            first=self.client.get(url).json()
            self.assertEqual(first["status"],"queued")
            self.assertEqual(len(first["results"]),1)
            self.client.post(url+"/retry")
            job=self.client.get(url).json()
            self.assertEqual(job["status"],"complete")
            self.assertEqual(len(job["logs"]),8)
            self.assertEqual(calls.count("Business profile"),1)
            self.assertEqual(self.client.get("/api/jobs").json()[0]["score"],75)

    def test_local_assets_and_validation(self):
        for url in ("/","/assets/desk.js","/assets/examples.json"):
            self.assertEqual(self.client.get(url).status_code,200)
        self.assertEqual(self.client.post("/api/jobs",json={}).status_code,422)
        self.assertEqual(self.client.get("/api/jobs/99").status_code,404)

    def test_html_import(self):
        self.assertEqual(extract("<nav>Menu</nav><main><p>New depot</p></main>"),"New depot")


class WorkflowChecks(unittest.TestCase):
    def setUp(self):
        self.sample = json.loads((app.ROOT / "static/examples.json").read_text())[0]

    def test_offline_guard(self):
        from acceptance import guarded_connect
        import socket
        with socket.socket() as sock:
            connect = guarded_connect(lambda sock, address: address)
            self.assertEqual(connect(sock, ("127.0.0.1", 80)), ("127.0.0.1", 80))
            with self.assertRaises(RuntimeError):
                connect(sock, ("192.0.2.1", 80))

    def test_contact_preferences(self):
        for reply in ("Unsubscribe", "Please stop emailing me", "Remove me from your list"):
            self.assertEqual(app.engine.explicit_reply_intent(reply), "unsubscribe")
        self.assertEqual(app.engine.explicit_reply_intent("Please check back then."), "later")
        self.assertEqual(app.engine.explicit_reply_intent("Could you show us the feature?"), "interested")
        self.assertIsNone(app.engine.explicit_reply_intent("Our team is reviewing this."))

    def test_unlisted_model_never_connects(self):
        with patch.object(app.engine,"MODEL","unsupported"), patch.object(app.engine,"request") as request:
            with self.assertRaises(ValueError):
                app.engine.generate("Business profile", self.sample, {})
            request.assert_not_called()

    def test_invalid_outputs_are_not_saved(self):
        for stage, bad in [
            ("Buying signal", {"signal":"certain", "reason":"test"}),
            ("Prospect research", {"quote":"fabricated", "finding":"test"}),
            ("Qualification", {"score":True, "reason":"test"}),
            ("Qualification", {"score":120, "reason":"test"}),
        ]:
            raw = {"message":{"content":json.dumps(bad)}}
            with patch.object(app.engine, "request", return_value=raw) as model, patch.object(app.engine, "retrieve", return_value=self.sample["evidence"]):
                with self.assertRaises(RuntimeError):
                    app.engine.generate(stage, self.sample, {})
                self.assertEqual(model.call_count, 2)

    def test_optout_overrides_unsafe_suggestion(self):
        self.sample["reply"] = "Unsubscribe"
        response = {"message":{"content":json.dumps({"intent":"unsubscribe","next_step":"Call tomorrow"})},"model":"test"}
        with patch.object(app.engine, "request", return_value=response):
            result, _ = app.engine.generate("Reply classification", self.sample, {})
        self.assertIn("Do not contact", result["next_step"])

    def test_email_direction(self):
        fields = dict(subject="Scheduling", observation=self.sample["evidence"],
                      value="We can help with scheduling.", question="Would a walkthrough help")
        response = {"model":"test","message":{"content":json.dumps(fields)}}
        with patch.object(app.engine, "request", return_value=response), patch.object(app.engine, "retrieve", return_value=self.sample["evidence"]):
            result, _ = app.engine.generate("Outreach draft", self.sample, {})
        self.assertTrue(result["body"].startswith("Hi " + self.sample["prospect"]))
        self.assertTrue(result["body"].endswith(self.sample["company"]))
        self.assertIn("Would a walkthrough help?", result["body"])

    def test_signal_requires_procurement_evidence(self):
        response = {"model":"test","message":{"content":json.dumps({"signal":"active","reason":"Test"})}}
        for evidence, expected in [("Expanding the team", "emerging"), ("Requested a proposal", "active")]:
            with patch.object(app.engine,"request",return_value=response), patch.object(app.engine,"retrieve",return_value=evidence):
                result, _ = app.engine.generate("Buying signal", self.sample, {})
            self.assertEqual(result["signal"], expected)

if __name__=="__main__": unittest.main()
