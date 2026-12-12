"""Point books at their PDF copies on GitHub Pages and remove the server copies, to free disk space.

    python manage.py pdfs_to_github            # show what would change
    python manage.py pdfs_to_github --apply    # do it

A server copy is removed only after its GitHub copy answers with the same size.
"""
import os
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand

from world.models import Ebook

BASE = "https://radiibrahimnuhu1207.github.io/radis-world-media/books/pdf/"


def remote_size(url):
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=30) as r:
        return int(r.headers.get("Content-Length", -1))


class Command(BaseCommand):
    help = "Move book PDFs to GitHub Pages links and delete the server copies"

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *a, apply=False, **kw):
        folder = os.path.join(settings.MEDIA_ROOT, "books", "pdf")
        used = set()
        for b in Ebook.objects.exclude(pdf=""):
            name = os.path.basename(b.pdf.name)
            path = os.path.join(folder, name)
            url = BASE + name
            local = os.path.getsize(path) if os.path.exists(path) else None
            try:
                rs = remote_size(url)
            except Exception as e:
                self.stdout.write(f"skip {b.slug}: GitHub copy not reachable ({e})"); used.add(name); continue
            if local is not None and rs != local:
                self.stdout.write(f"skip {b.slug}: size differs (server {local}, GitHub {rs})"); used.add(name); continue
            self.stdout.write(f"{'move' if apply else 'would move'} {b.slug} -> {url}")
            if apply:
                b.pdf_url = url; b.pdf = ""; b.save(update_fields=["pdf_url", "pdf"])
                if local is not None: os.remove(path)
        # PDFs no book uses any more (older uploads) that are safely on GitHub
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if name in used or not name.lower().endswith(".pdf") or Ebook.objects.filter(pdf=f"books/pdf/{name}").exists():
                continue
            path = os.path.join(folder, name)
            try:
                ok = remote_size(BASE + name) == os.path.getsize(path)
            except Exception:
                ok = False
            if ok:
                self.stdout.write(f"{'remove' if apply else 'would remove'} unused server copy {name} (kept on GitHub)")
                if apply: os.remove(path)
