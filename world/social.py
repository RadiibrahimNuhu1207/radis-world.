"""Continue with Google / Continue with Facebook.

Turned on by adding to .env:
  GOOGLE_CLIENT_ID=...      GOOGLE_CLIENT_SECRET=...
  FACEBOOK_APP_ID=...       FACEBOOK_APP_SECRET=...
Redirect addresses to register with Google / Meta:
  {SITE_URL}/auth/google/callback/      {SITE_URL}/auth/facebook/callback/
"""
import json
import random
import re
import secrets
import urllib.parse
import urllib.request

from django.conf import settings
from django.core import signing
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import redirect

from .avatars import AVATAR_IDS
from .models import Profile, SocialLogin

FB = "v19.0"


def providers():
    """Which buttons the welcome page shows."""
    return {"google": bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET),
            "facebook": bool(settings.FACEBOOK_APP_ID and settings.FACEBOOK_APP_SECRET)}


def _callback(request, provider):
    base = (settings.SITE_URL or "").rstrip("/") or request.build_absolute_uri("/").rstrip("/")
    return f"{base}/auth/{provider}/callback/"


def _get(url, data=None):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None,
                                 headers={"Accept": "application/json", "User-Agent": "RadisWorld"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())


def start(request, provider):
    if not providers().get(provider):
        return redirect("/")
    # a signed, time-limited state: works even when the phone's Facebook/Google app opens the return link
    # in a different browser than the one that started (so no session cookie can be relied on)
    state = signing.dumps({"p": provider, "n": secrets.token_urlsafe(8)}, salt="oauth")
    if provider == "google":
        q = {"client_id": settings.GOOGLE_CLIENT_ID, "redirect_uri": _callback(request, "google"), "response_type": "code",
             "scope": "openid email profile", "state": state, "prompt": "select_account"}
        return redirect("https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(q))
    q = {"client_id": settings.FACEBOOK_APP_ID, "redirect_uri": _callback(request, "facebook"), "state": state,
         "scope": "public_profile", "response_type": "code"}
    return redirect(f"https://www.facebook.com/{FB}/dialog/oauth?" + urllib.parse.urlencode(q))


def _profile(request, provider, code):
    """(uid, name) of the person who just signed in with the provider."""
    if provider == "google":
        tok = _get("https://oauth2.googleapis.com/token", {
            "code": code, "client_id": settings.GOOGLE_CLIENT_ID, "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": _callback(request, "google"), "grant_type": "authorization_code"})
        req = urllib.request.Request("https://www.googleapis.com/oauth2/v3/userinfo",
                                     headers={"Authorization": "Bearer " + tok["access_token"]})
        with urllib.request.urlopen(req, timeout=15) as r:
            info = json.loads(r.read().decode())
        return info["sub"], info.get("given_name") or info.get("name") or "Reader"
    tok = _get(f"https://graph.facebook.com/{FB}/oauth/access_token?" + urllib.parse.urlencode({
        "client_id": settings.FACEBOOK_APP_ID, "client_secret": settings.FACEBOOK_APP_SECRET,
        "redirect_uri": _callback(request, "facebook"), "code": code}))
    info = _get(f"https://graph.facebook.com/{FB}/me?" + urllib.parse.urlencode({"fields": "id,first_name,name", "access_token": tok["access_token"]}))
    return info["id"], info.get("first_name") or info.get("name") or "Reader"


def _free_name(name):
    base = re.sub(r"[^\w.\- ]", "", name).strip()[:24] or "Reader"
    if len(base) < 3:
        base = (base + "Reader")[:24]
    cand, n = base, 1
    while User.objects.filter(username__iexact=cand).exists():
        n += 1
        cand = f"{base} {n}"
    return cand


def callback(request, provider):
    if provider not in ("google", "facebook") or not providers().get(provider):
        return redirect("/")
    if request.GET.get("error") or not request.GET.get("code"):
        return redirect("/")                                   # they pressed Cancel
    try:
        st = signing.loads(request.GET.get("state", ""), salt="oauth", max_age=900)
        if st.get("p") != provider:
            raise signing.BadSignature
    except signing.BadSignature:
        return redirect("/?login=failed")
    try:
        uid, name = _profile(request, provider, request.GET["code"])
    except Exception:
        return redirect("/?login=failed")
    link = SocialLogin.objects.filter(provider=provider, uid=uid).select_related("user").first()
    if link:
        user = link.user
    else:
        with transaction.atomic():
            user = User.objects.create(username=_free_name(name))
            user.set_unusable_password(); user.save()
            Profile.objects.create(user=user, avatar=random.choice(sorted(AVATAR_IDS)), question="", answer_hash="!")
            SocialLogin.objects.create(user=user, provider=provider, uid=uid)
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    request.session.set_expiry(settings.SESSION_COOKIE_AGE)
    return redirect("/")
