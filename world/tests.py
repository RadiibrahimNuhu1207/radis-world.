import json

from django.contrib.auth.models import User
from django.test import TestCase

from .models import Visit

UA = {"HTTP_USER_AGENT": "Mozilla/5.0 (iPhone) Mobile Safari"}


class AccountTests(TestCase):
    def post(self, path, **body):
        return self.client.post(f"/api/account/{path}/", json.dumps(body), content_type="application/json", **UA)

    def signup(self, name="Neema", pw="kisima42"):
        return self.post("signup", name=name, password=pw, question="food", answer=" Pilau ", avatar="s-denzel")

    def test_signup_login_logout(self):
        r = self.signup()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["me"]["avatar"], "s-denzel")
        self.assertEqual(self.client.get("/api/account/me/").json()["me"]["name"], "Neema")
        self.post("logout")
        self.assertIsNone(self.client.get("/api/account/me/").json()["me"])
        self.assertEqual(self.post("login", name="neema", password="wrong").status_code, 401)
        self.assertEqual(self.post("login", name="NEEMA", password="kisima42").status_code, 200)

    def test_name_taken_and_weak_password(self):
        self.signup()
        self.assertEqual(self.signup(name="neema").json()["error"], "name_taken")
        self.assertEqual(self.signup(name="Juma", pw="123456").json()["error"], "weak_password")
        self.assertEqual(self.signup(name="x").json()["error"], "bad_name")

    def test_reset_with_security_answer(self):
        self.signup(); self.post("logout")
        self.assertEqual(self.post("forgot", name="Neema").json()["question"], "food")
        self.assertEqual(self.post("reset", name="Neema", answer="ugali", password="mpyaSana9").status_code, 401)
        self.assertEqual(self.post("reset", name="Neema", answer="PILAU", password="mpyaSana9").status_code, 200)
        self.assertTrue(User.objects.get(username="Neema").check_password("mpyaSana9"))

    def test_lock_after_many_wrong_answers(self):
        self.signup(); self.post("logout")
        for _ in range(5):
            self.post("reset", name="Neema", answer="no", password="mpyaSana9")
        self.assertEqual(self.post("reset", name="Neema", answer="pilau", password="mpyaSana9").status_code, 429)

    def test_staff_cannot_reset_by_question(self):
        User.objects.create_user("boss", password="x-long-pass", is_staff=True)
        self.assertEqual(self.post("forgot", name="boss").status_code, 404)

    def test_profile_avatar_and_data(self):
        self.signup()
        r = self.post("profile", avatar="o-lion", data={"list": ["a:x"]})
        self.assertEqual(r.json()["me"]["avatar"], "o-lion")
        self.assertEqual(r.json()["me"]["data"]["list"], ["a:x"])
        self.assertEqual(self.post("profile", avatar="not-real").json()["me"]["avatar"], "o-lion")


class VisitTests(TestCase):
    def test_page_view_counted_with_cookie_and_bots_skipped(self):
        r = self.client.get("/", **UA)
        self.assertEqual(Visit.objects.count(), 1)
        self.assertIn("rwv", r.cookies)
        self.client.get("/", HTTP_USER_AGENT="Googlebot/2.1")
        self.client.get("/api/data/", **UA)
        self.assertEqual(Visit.objects.count(), 1)
        self.client.post("/api/hit/", json.dumps({"k": "Book · b:x"}), content_type="application/json", **UA)
        self.assertEqual(Visit.objects.filter(item="Book · b:x").count(), 1)
        self.assertEqual(Visit.objects.values("visitor").distinct().count(), 1)


class GateTests(TestCase):
    def test_visitors_see_sign_in_first(self):
        r = self.client.get("/", **UA)
        self.assertContains(r, "f-up")
        self.assertEqual(self.client.get("/api/data/").status_code, 401)
        User.objects.create_user("Neema", password="kisima42")
        self.client.login(username="Neema", password="kisima42")
        self.assertNotContains(self.client.get("/", **UA), 'id="f-up"')
        self.assertEqual(self.client.get("/api/data/").status_code, 200)

    def test_own_security_question(self):
        b = dict(name="Juma", password="kisima42", question="own", own_question="Jina la mbuzi wa babu?", answer="Bonge")
        r = self.client.post("/api/account/signup/", json.dumps(b), content_type="application/json", **UA)
        self.assertEqual(r.json()["me"]["question"], "Jina la mbuzi wa babu?")
        b2 = dict(b, name="Ali", own_question="no")
        r = self.client.post("/api/account/signup/", json.dumps(b2), content_type="application/json", **UA)
        self.assertEqual(r.json()["error"], "bad_question")
