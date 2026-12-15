import os
import tempfile
import unittest

from app import app, init_db


class QuickLinkTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        app.config["TESTING"] = True
        app.config["DATABASE"] = os.path.join(self.temp_dir.name, "test.sqlite3")
        app.config["BASE_URL"] = "http://quick.test"

        with app.app_context():
            init_db()

        self.client = app.test_client()
    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_short_link(self):
        response = self.client.post("/api/shorten", json={
            "url": "https://example.com/a/long/path",
            "title": "Example",
            "expiry_days": "never"
        })
        self.assertEqual(response.status_code, 201)
        self.assertIn("short_url", response.get_json())

    def test_reject_invalid_url(self):
        response = self.client.post("/api/shorten", json={"url": "not-a-url"})
        self.assertEqual(response.status_code, 400)

    def test_custom_alias_and_redirect_click(self):
        response = self.client.post("/api/shorten", json={
            "url": "https://example.com",
            "custom_code": "mydemo"
        })
        self.assertEqual(response.status_code, 201)
        redirect_response = self.client.get("/mydemo")
        self.assertEqual(redirect_response.status_code, 302)
        details = self.client.get("/api/urls/mydemo").get_json()
        self.assertEqual(details["clicks"], 1)

    def test_duplicate_alias_rejected(self):
        payload = {"url": "https://example.com", "custom_code": "mydemo"}
        self.assertEqual(self.client.post("/api/shorten", json=payload).status_code, 201)
        self.assertEqual(self.client.post("/api/shorten", json=payload).status_code, 409)

    def test_delete_link(self):
        self.client.post("/api/shorten", json={
            "url": "https://example.com", "custom_code": "deleteme"
        })
        self.assertEqual(self.client.delete("/api/urls/deleteme").status_code, 200)
        self.assertEqual(self.client.get("/api/urls/deleteme").status_code, 404)


if __name__ == "__main__":
    unittest.main()
