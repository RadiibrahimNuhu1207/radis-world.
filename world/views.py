import json

from django.conf import settings
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.templatetags.static import static
from django.views.decorators.cache import cache_control
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from .accounts import me_dict
from .social import providers as social_providers
from .avatars import AVATARS
from .models import (SECURITY_QUESTIONS, LANGUAGES, REGIONS, TOPICS, Artwork, Audiobook, Comic, Ebook, HistoryEntry, MusicTrack, PushSubscription,
                     Status, Video)

PUB = Status.PUBLISHED


def reader_links():
    # Existing server-only routes differ across installations.
    from django.urls import resolve, Resolver404
    links = {}
    for label, path in (("writers", "/writers/"), ("orders", "/print/"),
                        ("payments", "/paypal/history/"), ("archive", "/today-in-history/")):
        try:
            resolve(path)
        except Resolver404:
            continue
        links[label] = path
    return links


def app_data():
    return {
        "links": reader_links(),
        "topics": [t for t, _ in TOPICS],
        "regions": [r for r, _ in REGIONS],
        "history": [e.as_dict() for e in HistoryEntry.objects.filter(status=PUB)
                    .prefetch_related("translations", "narrations")],
        "videos": [v.as_dict() for v in Video.objects.filter(status=PUB)],
        "audiobooks": [a.as_dict() for a in Audiobook.objects.filter(status=PUB).prefetch_related("chapters")],
        "comics": [c.as_dict() for c in Comic.objects.filter(status=PUB).prefetch_related("pages")],
        "books": [b.as_dict() for b in Ebook.objects.filter(status=PUB).prefetch_related("chapters")],
        "art": [a.as_dict() for a in Artwork.objects.filter(status=PUB)],
        "music": [m.as_dict() for m in MusicTrack.objects.filter(status=PUB)],
        "channel": settings.YOUTUBE_CHANNEL, "channel_id": settings.YOUTUBE_CHANNEL_ID,
        "avatars": [{"id": i, "group": g, "name": n, "src": static(f"world/avatars/{i}.webp")} for i, g, n in AVATARS],
        "questions": SECURITY_QUESTIONS,
    }


@ensure_csrf_cookie
def home(request):
    if not request.user.is_authenticated:          # members only: everyone signs in or creates an account first
        return render(request, "world/welcome.html", {"avatars": [{"id": i, "group": g, "name": n, "src": static(f"world/avatars/{i}.webp")} for i, g, n in AVATARS],
                                                      "questions": [k for k, _ in SECURITY_QUESTIONS],
                                                      "wall": [static(f"world/avatars/{i}.webp") for i, g, _ in AVATARS if g == "story"],
                                                      "social": social_providers(), "login_failed": request.GET.get("login") == "failed"})
    return render(request, "world/index.html", {"data": {**app_data(), "me": me_dict(request.user)},
                                                "vapid_public_key": settings.VAPID_PUBLIC_KEY})


def share_history(request, slug):
    e = get_object_or_404(HistoryEntry, slug=slug, status=PUB)
    img = e.image_horizontal or e.artwork or e.image_vertical
    return render(request, "world/share.html", {
        "title": e.title, "desc": e.text, "body": e.text, "target": f"/#h-{e.slug}", "kind": "History",
        "image": img.url if img else "", "lang": "en",
    })


def share_book(request, slug):
    b = get_object_or_404(Ebook, slug=slug, status=PUB)
    return render(request, "world/share.html", {
        "title": b.title, "desc": b.description or b.title, "body": b.description, "target": f"/#b-{b.slug}",
        "kind": "Book", "author": b.author, "image": b.cover.url if b.cover else "", "lang": b.language, "tall": True,
    })


def share_comic(request, slug):
    c = get_object_or_404(Comic, slug=slug, status=PUB)
    first = c.pages.first()
    img = c.cover.url if c.cover else (first.src if first else "")
    return render(request, "world/share.html", {
        "title": c.title, "desc": c.description or c.title, "body": c.description, "target": f"/#c-{c.slug}",
        "kind": "Comic", "image": img, "lang": c.language, "tall": True,
    })


def sitemap(request):
    base = f"{request.scheme}://{request.get_host()}"
    rows = [(f"{base}/", None)]
    rows += [(f"{base}/book/{b.slug}/", b.created) for b in Ebook.objects.filter(status=PUB)]
    rows += [(f"{base}/comic/{c.slug}/", c.created) for c in Comic.objects.filter(status=PUB)]
    rows += [(f"{base}/history/{e.slug}/", e.updated) for e in HistoryEntry.objects.filter(status=PUB)]
    rows += [(f"{base}/watch/{v.youtube_id}/", v.created) for v in Video.objects.filter(status=PUB)]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, when in rows:
        xml.append(f"<url><loc>{loc}</loc>" + (f"<lastmod>{when:%Y-%m-%d}</lastmod>" if when else "") + "</url>")
    xml.append("</urlset>")
    return HttpResponse("\n".join(xml), content_type="application/xml")


def robots(request):
    base = f"{request.scheme}://{request.get_host()}"
    return HttpResponse(f"User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: {base}/sitemap.xml\n", content_type="text/plain")


def ads_txt(request):
    return HttpResponse("google.com, pub-8451853538699631, DIRECT, f08c47fec0942fa0\n", content_type="text/plain")


PRIVACY = """Radi's World (radisworld.pythonanywhere.com) shares stories, history, books, comics and art by Radi the Storyteller.

What we collect
You need a free account to enter. We keep your chosen name, your password and the answer to your security question (both stored scrambled, so no one can read them), your profile picture, your list and your listening progress. If you choose to subscribe to updates, we keep the details you give us only to send those updates, and you can unsubscribe at any time.

Signing in with Google or Facebook
If you choose Continue with Google or Continue with Facebook, we receive only your first name and an account number from Google or Facebook, used to recognise you next time. We do not receive your password, email, friends or posts, and we never post anything for you.

Deleting your account and data
You can ask us at any time to delete your account and everything we keep about you. Send a message to Radi the Storyteller through the YouTube channel https://www.youtube.com/@radibrahimnuhu with the name you use on Radi's World. We delete the account within 7 days. If you signed in with Facebook, you can also remove Radi's World from your Facebook settings under Apps and websites.

Visit counts
To know how many people visit and what they open, we count page views. Each browser gets a random number in a cookie; we do not keep your IP address. Audiobooks you save for offline listening stay on your own device.

Advertising and cookies
This site uses Google AdSense to show ads. Google and its partners use cookies to show ads based on your visits to this site and other sites on the internet. You can turn off personalised ads at https://adssettings.google.com, and learn how Google uses this data at https://policies.google.com/technologies/partner-sites.

Videos
Videos are played from YouTube, which may set its own cookies under Google's privacy policy.

Contact
For any question about your privacy, contact Radi the Storyteller through the YouTube channel https://www.youtube.com/@radibrahimnuhu."""


def privacy(request):
    return render(request, "world/share.html", {
        "title": "Privacy policy", "desc": "How Radi's World handles your data, cookies and ads.", "body": PRIVACY, "target": "/", "kind": "",
    })


def share_video(request, vid):
    v = get_object_or_404(Video, youtube_id=vid, status=PUB)
    return render(request, "world/share.html", {
        "title": v.title, "desc": v.description, "body": v.description, "target": f"/#v-{v.youtube_id}", "kind": "Video",
        "image": f"https://i.ytimg.com/vi/{v.youtube_id}/hqdefault.jpg",
    })


def api_data(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "signin"}, status=401)
    return JsonResponse(app_data(), json_dumps_params={"ensure_ascii": False})


@require_POST
def api_subscribe(request):
    try:
        body = json.loads(request.body)
        sub, keys = body["subscription"], body["subscription"]["keys"]
    except (KeyError, ValueError, TypeError):
        return HttpResponseBadRequest("bad subscription")
    lang = body.get("lang") if body.get("lang") in dict(LANGUAGES) else "en"
    topics = ",".join(t for t in body.get("topics", []) if t in dict(TOPICS))
    PushSubscription.objects.update_or_create(
        endpoint=sub["endpoint"],
        defaults={"p256dh": keys["p256dh"], "auth": keys["auth"], "lang": lang, "topics": topics, "failures": 0})
    return JsonResponse({"ok": True})


@require_POST
def api_unsubscribe(request):
    try:
        endpoint = json.loads(request.body)["endpoint"]
    except (KeyError, ValueError, TypeError):
        return HttpResponseBadRequest("bad request")
    PushSubscription.objects.filter(endpoint=endpoint).delete()
    return JsonResponse({"ok": True})


def manifest(request):
    data = {
        "name": "Radi's World", "short_name": "Radi's World",
        "description": "Stories, history, books, audiobooks, comics and art by Radi the Storyteller.",
        "lang": "en", "start_url": "/", "scope": "/", "display": "standalone", "orientation": "any",
        "background_color": "#0B0F1A", "theme_color": "#0B0F1A",
        "icons": [
            {"src": static("world/icons/icon-192.png") + "?v=5", "sizes": "192x192", "type": "image/png"},
            {"src": static("world/icons/icon-512.png") + "?v=5", "sizes": "512x512", "type": "image/png"},
            {"src": static("world/icons/icon-maskable-512.png") + "?v=5", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    return JsonResponse(data, content_type="application/manifest+json", json_dumps_params={"ensure_ascii": False})


@cache_control(no_cache=True)
def service_worker(request):
    shell = [static(f"world/{p}") for p in ("i18n.js", "sfx/page1.mp3", "sfx/page2.mp3", "sfx/page3.mp3",
                                            "sfx/open.mp3", "sfx/close.mp3", "icons/icon-192.png")]
    js = render(request, "world/sw.js", {"shell": shell}).content
    return HttpResponse(js, content_type="application/javascript")
