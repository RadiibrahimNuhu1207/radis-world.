"""Radi's World — member accounts (name + password, security question to reset) and visit counting."""
import json
import re
import secrets
from datetime import timedelta

from django.contrib.auth import authenticate, login, logout, password_validation
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .avatars import AVATAR_IDS
from .models import SECURITY_QUESTIONS, Profile, Visit

QUESTIONS = dict(SECURITY_QUESTIONS)
NAME_RE = re.compile(r"^[\w.\- ]{3,30}$")
MAX_TRIES, LOCK_MIN = 5, 15
COOKIE = "rwv"
BOTS = re.compile(r"bot|crawl|spider|slurp|preview|facebookexternalhit|whatsapp|monitor|curl|python|wget", re.I)


def _body(request):
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        return {}


def _question(b):
    """A ready question key, or the member's own question written in full."""
    q = (b.get("question") or "").strip()
    if q in QUESTIONS:
        return q
    own = " ".join(str(b.get("own_question") or "").split())
    return own if q == "own" and 6 <= len(own) <= 150 else ""


def _err(code, status=400, **extra):
    return JsonResponse({"ok": False, "error": code, **extra}, status=status)


def _norm(answer):
    return " ".join(str(answer or "").lower().split())


def me_dict(user):
    if not user or not user.is_authenticated:
        return None
    p = getattr(user, "profile", None)
    return {"name": user.username, "avatar": p.avatar if p else "", "question": p.question if p else "",
            "data": p.data if p else {}, "since": user.date_joined.strftime("%Y-%m-%d")}


def _find(name):
    return User.objects.filter(username__iexact=(name or "").strip()).select_related("profile").first()


def _locked(p):
    return p.locked_until and p.locked_until > timezone.now()


def _fail(p):
    p.failed += 1
    if p.failed >= MAX_TRIES:
        p.failed, p.locked_until = 0, timezone.now() + timedelta(minutes=LOCK_MIN)
    p.save(update_fields=["failed", "locked_until"])


def _ok(p):
    if p.failed or p.locked_until:
        p.failed, p.locked_until = 0, None
        p.save(update_fields=["failed", "locked_until"])


def _check_password(pw, user=None):
    try:
        password_validation.validate_password(pw, user)
        return None
    except ValidationError as e:
        return " ".join(e.messages)


@require_POST
def signup(request):
    b = _body(request)
    name, pw = (b.get("name") or "").strip(), b.get("password") or ""
    q, ans, av = _question(b), _norm(b.get("answer")), b.get("avatar") or ""
    if not NAME_RE.match(name):
        return _err("bad_name")
    if not q:
        return _err("bad_question")
    if len(ans) < 2:
        return _err("bad_answer")
    if av and av not in AVATAR_IDS:
        av = ""
    if _find(name):
        return _err("name_taken")
    msg = _check_password(pw, User(username=name))
    if msg:
        return _err("weak_password", detail=msg)
    with transaction.atomic():
        u = User.objects.create_user(username=name, password=pw)
        Profile.objects.create(user=u, question=q, answer_hash=make_password(ans), avatar=av,
                               data=b.get("data") if isinstance(b.get("data"), dict) else {})
    login(request, u)
    return JsonResponse({"ok": True, "me": me_dict(u)})


@require_POST
def signin(request):
    b = _body(request)
    u = _find(b.get("name"))
    p = getattr(u, "profile", None) if u else None
    if p and _locked(p):
        return _err("locked", 429, minutes=LOCK_MIN)
    user = authenticate(request, username=u.username, password=b.get("password") or "") if u else None
    if not user:
        if p:
            _fail(p)
        return _err("wrong_login", 401)
    if p:
        _ok(p)
    login(request, user)
    return JsonResponse({"ok": True, "me": me_dict(user)})


@require_POST
def signout(request):
    logout(request)
    return JsonResponse({"ok": True})


def me(request):
    return JsonResponse({"ok": True, "me": me_dict(request.user)})


@require_POST
def forgot_question(request):
    """Step 1 of a reset: give the security question for a name."""
    u = _find(_body(request).get("name"))
    p = getattr(u, "profile", None) if u else None
    if not p or u.is_staff:
        return _err("no_question", 404)
    return JsonResponse({"ok": True, "question": p.question})


@require_POST
def forgot_reset(request):
    """Step 2: the right answer sets a new password."""
    b = _body(request)
    u = _find(b.get("name"))
    p = getattr(u, "profile", None) if u else None
    if not p or u.is_staff:
        return _err("no_question", 404)
    if _locked(p):
        return _err("locked", 429, minutes=LOCK_MIN)
    if not check_password(_norm(b.get("answer")), p.answer_hash):
        _fail(p)
        return _err("wrong_answer", 401)
    pw = b.get("password") or ""
    msg = _check_password(pw, u)
    if msg:
        return _err("weak_password", detail=msg)
    u.set_password(pw)
    u.save(update_fields=["password"])
    _ok(p)
    login(request, u)
    return JsonResponse({"ok": True, "me": me_dict(u)})


@require_POST
def update_profile(request):
    if not request.user.is_authenticated:
        return _err("signin", 401)
    b = _body(request)
    p, _ = Profile.objects.get_or_create(user=request.user, defaults={"question": "pet", "answer_hash": "!"})
    fields = []
    if "avatar" in b and (b["avatar"] in AVATAR_IDS or b["avatar"] == ""):
        p.avatar = b["avatar"]; fields.append("avatar")
    if isinstance(b.get("data"), dict) and len(json.dumps(b["data"])) < 60000:
        p.data = b["data"]; fields.append("data")
    if _question(b) and len(_norm(b.get("answer"))) >= 2:
        if not request.user.check_password(b.get("password") or ""):
            return _err("wrong_login", 401)
        p.question, p.answer_hash = _question(b), make_password(_norm(b["answer"])); fields += ["question", "answer_hash"]
    if fields:
        p.save(update_fields=fields)
    return JsonResponse({"ok": True, "me": me_dict(request.user)})


# ---------------------------------------------------------------- visits
def _device(ua):
    ua = ua.lower()
    if "tv" in ua or "smart-tv" in ua or "tizen" in ua or "webos" in ua:
        return "TV"
    if "ipad" in ua or "tablet" in ua:
        return "Tablet"
    if "mobi" in ua or "android" in ua or "iphone" in ua:
        return "Phone"
    return "Computer"


def _visitor(request):
    v = request.COOKIES.get(COOKIE, "")
    return v if re.fullmatch(r"[0-9a-f]{32}", v) else ""


def record(request, item=""):
    ua = request.META.get("HTTP_USER_AGENT", "")
    if not ua or BOTS.search(ua):
        return None
    vid = _visitor(request) or secrets.token_hex(16)
    ref = request.META.get("HTTP_REFERER", "")
    host = request.get_host()
    Visit.objects.create(day=timezone.localdate(), visitor=vid, path=request.path[:200], item=item[:200],
                         user=request.user if request.user.is_authenticated else None,
                         device=_device(ua), referrer="" if host in ref else ref[:200])
    return vid


@require_POST
def hit(request):
    """The page tells us which item was opened (a book, a video...)."""
    k = str(_body(request).get("k", ""))[:200]
    if k:
        record(request, k)
    return JsonResponse({"ok": True})


class VisitMiddleware:
    """Counts page views of the site (not admin, files or background calls) and gives each browser a random id."""
    PAGES = re.compile(r"^/($|history/|watch/|book/|comic/|privacy/)")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.method == "GET" and response.status_code == 200 and self.PAGES.match(request.path):
            try:
                vid = record(request)
            except Exception:  # counting must never break the site
                vid = None
            if vid and not _visitor(request):
                response.set_cookie(COOKIE, vid, max_age=60 * 60 * 24 * 400, samesite="Lax",
                                    secure=request.is_secure(), httponly=True)
        return response
