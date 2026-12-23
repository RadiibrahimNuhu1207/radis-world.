"""Radi's World — data models.

Content types: HistoryEntry (with translations + narrations), Video (Radi Stories, from YouTube),
Audiobook (+ chapters), Comic (+ pages). English is the default language.
"""
import re

from django.db import models

LANGUAGES = [
    ("en", "English"),
    ("sw", "Kiswahili"),
    ("fr", "Français"),
    ("ar", "العربية"),
    ("ko", "한국어"),
    ("ja", "日本語"),
    ("zh", "中文"),
    ("es", "Español"),
]
TOPICS = [(c, c) for c in ["Tanzania", "Afrika", "Dunia", "Sayansi", "Michezo", "Bahari", "Hadithi", "Utamaduni", "Siasa", "Vita"]]
REGIONS = [
    ("tanzania", "Tanzania"), ("east_africa", "East Africa"), ("africa", "Africa"),
    ("europe", "Europe"), ("asia", "Asia"), ("middle_east", "Middle East"),
    ("americas", "Americas"), ("oceania", "Oceania"), ("world", "World"), ("space", "Space"),
]
VOICES = [("female", "Female"), ("male", "Male"), ("child", "Child")]

MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "sw": ["Januari", "Februari", "Machi", "Aprili", "Mei", "Juni", "Julai", "Agosti", "Septemba", "Oktoba", "Novemba", "Desemba"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
    "ar": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
}


def date_label(day, month, lang="en"):
    if lang in ("ja", "zh"):
        return f"{month}月{day}日"
    if lang == "ko":
        return f"{month}월 {day}일"
    if lang == "en":
        return f"{MONTHS['en'][month - 1]} {day}"
    m = MONTHS.get(lang, MONTHS["en"])[month - 1]
    return f"{day} de {m}" if lang == "es" else f"{day} {m}"


class Status(models.TextChoices):
    DRAFT = "draft", "Draft (not visible)"
    PUBLISHED = "published", "Published"


def url(f):
    return f.url if f else ""


def thumb(f, w=480):
    """URL of a small preview copy (max w px wide) of an image, made once and kept in media/thumbs/.

    Cards on the home page use these; the full image is still used when an item is opened.
    Falls back to the original image if the preview can't be made.
    """
    if not f:
        return ""
    try:
        import os
        from django.conf import settings
        from PIL import Image, ImageOps
        name = f"thumbs/{w}/{f.name.rsplit('.', 1)[0]}.jpg"
        path = os.path.join(settings.MEDIA_ROOT, name)
        if not os.path.exists(path) or os.path.getsize(path) == 0:   # an empty file means an earlier try failed
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with Image.open(f.path) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                if im.width > w:
                    im.thumbnail((w, w * 10), Image.LANCZOS)
                tmp = path + ".part"
                im.save(tmp, "JPEG", quality=82, optimize=True, progressive=True)
                os.replace(tmp, path)                                  # never leave a half-written picture
        return settings.MEDIA_URL + name
    except Exception:
        return f.url


# ---------------------------------------------------------------- history
class HistoryEntry(models.Model):
    """One moment in world history. Base text is English; other languages live in translations."""

    slug = models.SlugField(unique=True)
    year = models.IntegerField(help_text="Negative for BCE, e.g. -2560")
    undated = models.BooleanField(default=False, help_text="An old tradition with no fixed date (myths). The year is then only used for ordering.")
    circa = models.BooleanField(default=False, help_text="Approximate year (shown as 'c.')")
    month = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Optional — needed for 'On this day'")
    day = models.PositiveSmallIntegerField(null=True, blank=True)
    title = models.CharField("title (English)", max_length=200)
    place = models.CharField("place (English)", max_length=120, blank=True)
    text = models.TextField("story (English)")
    topic = models.CharField(max_length=20, choices=TOPICS)
    region = models.CharField(max_length=20, choices=REGIONS)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    featured = models.BooleanField(default=False)
    video_vertical = models.FileField(upload_to="history/videos/", blank=True, help_text="9:16 video")
    video_horizontal = models.FileField(upload_to="history/videos/", blank=True, help_text="16:9 video")
    image_vertical = models.ImageField(upload_to="history/images/", blank=True)
    image_horizontal = models.ImageField(upload_to="history/images/", blank=True)
    artwork = models.ImageField(upload_to="history/art/", blank=True,
                                help_text="Picture shown on cards and the home page. Landscape (16:9), with no words on it.")
    sources = models.TextField(blank=True, help_text="Where the facts come from (not shown to users)")
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["year", "month", "day"]
        verbose_name_plural = "history entries"

    def __str__(self):
        return f"{self.year} — {self.title}"

    def localized(self, lang):
        for t in self.translations.all():
            if t.lang == lang:
                return t.title or self.title, t.place or self.place, t.text or self.text
        return self.title, self.place, self.text

    def as_dict(self):
        tr = {"en": {"title": self.title, "place": self.place, "text": self.text}}
        tr.update({t.lang: {"title": t.title, "place": t.place, "text": t.text} for t in self.translations.all()})
        return {
            "id": self.slug, "y": self.year, "circa": self.circa, "und": self.undated,
            "d": f"{self.day:02d}-{self.month:02d}" if self.day and self.month else None,
            "m": self.month, "cat": self.topic, "region": self.region, "featured": self.featured, "tr": tr,
            "v916": url(self.video_vertical), "v169": url(self.video_horizontal),
            "h916": url(self.image_vertical), "h169": url(self.image_horizontal), "art": url(self.artwork), "tart": thumb(self.artwork, 720),
            "narr": [{"lang": n.lang, "voice": n.voice, "url": n.audio.url, "by": n.narrator} for n in self.narrations.all() if n.audio],
            "illustrations": [{"url": i.image.url, "caption": i.caption, "alt": i.alt_text,
                               "after": i.after_heading, "order": i.order}
                              for i in self.illustrations.all() if i.image],
        }


class HistoryIllustration(models.Model):
    """An inline image supporting a history article, optionally placed after a section heading."""

    entry = models.ForeignKey(HistoryEntry, on_delete=models.CASCADE, related_name="illustrations")
    image = models.ImageField(upload_to="history/illustrations/")
    caption = models.CharField(max_length=240, blank=True)
    alt_text = models.CharField(max_length=240, blank=True, help_text="Describe the image for screen readers.")
    after_heading = models.CharField(max_length=200, blank=True,
                                     help_text="Optional exact section heading, without ##. Leave blank to show after the introduction.")
    order = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "article illustration"
        verbose_name_plural = "article illustrations"

    def __str__(self):
        return self.caption or "Illustration for " + self.entry.title


class HistoryTranslation(models.Model):
    entry = models.ForeignKey(HistoryEntry, on_delete=models.CASCADE, related_name="translations")
    lang = models.CharField(max_length=5, choices=LANGUAGES[1:])
    title = models.CharField(max_length=200)
    place = models.CharField(max_length=120, blank=True)
    text = models.TextField()

    class Meta:
        unique_together = ("entry", "lang")
        ordering = ["lang"]


class Narration(models.Model):
    """A recorded (or AI-generated) reading of a history story in one language and voice."""

    entry = models.ForeignKey(HistoryEntry, on_delete=models.CASCADE, related_name="narrations")
    lang = models.CharField(max_length=5, choices=LANGUAGES)
    voice = models.CharField(max_length=10, choices=VOICES)
    audio = models.FileField(upload_to="history/narrations/")
    narrator = models.CharField(max_length=80, blank=True, help_text="e.g. Radi, or the AI voice name")

    class Meta:
        unique_together = ("entry", "lang", "voice")
        ordering = ["lang", "voice"]


# ---------------------------------------------------------------- Radi Stories (YouTube)
YOUTUBE_ID = re.compile(r"(?:v=|youtu\.be/|shorts/|embed/|live/)([A-Za-z0-9_-]{11})")


class Video(models.Model):
    class Kind(models.TextChoices):
        STORY = "story", "Story (hadithi)"
        FEATURE = "feature", "Feature (makala)"
        SHORT = "short", "Short"
        OTHER = "other", "Other"

    youtube_id = models.CharField(max_length=11, unique=True, help_text="Paste a YouTube link — the id is taken from it")
    title = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    class Topic(models.TextChoices):
        SIMULIZI = "simulizi", "Simulizi (stories)"
        HISTORIA = "historia", "Historia & watu (history & people)"
        MASHAIRI = "mashairi", "Mashairi (poetry)"
        MAISHA = "maisha", "Afya & maisha (health & life)"
        VITABU = "vitabu", "Vitabu (books)"
        TEASER = "teaser", "Teasers"

    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.STORY)
    topic = models.CharField(max_length=12, choices=Topic.choices, blank=True, help_text="Which row it shows in on the Videos page")
    duration = models.PositiveIntegerField(default=0, help_text="Length in seconds")
    views = models.PositiveIntegerField(default=0, help_text="YouTube views (for the Most watched row)")
    language = models.CharField(max_length=5, choices=LANGUAGES, default="sw")
    published = models.DateTimeField(null=True, blank=True)
    featured = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PUBLISHED)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-published", "-created"]

    def __str__(self):
        return self.title or self.youtube_id

    @staticmethod
    def extract_id(value):
        value = (value or "").strip()
        m = YOUTUBE_ID.search(value)
        if m:
            return m.group(1)
        return value if re.fullmatch(r"[A-Za-z0-9_-]{11}", value) else None

    def as_dict(self):
        return {
            "id": self.youtube_id, "title": self.title, "desc": self.description[:600], "kind": self.kind,
            "topic": self.topic, "dur": self.duration, "views": self.views,
            "lang": self.language, "featured": self.featured,
            "date": self.published.date().isoformat() if self.published else None,
            "thumb": f"https://i.ytimg.com/vi/{self.youtube_id}/hqdefault.jpg",
        }


# ---------------------------------------------------------------- audiobooks
class Audiobook(models.Model):
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=120, default="Radi the Storyteller")
    narrator = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    cover = models.ImageField(upload_to="audiobooks/covers/", blank=True)
    language = models.CharField(max_length=5, choices=LANGUAGES, default="sw")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    featured = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return self.title

    def as_dict(self):
        return {
            "id": self.slug, "title": self.title, "author": self.author, "narrator": self.narrator,
            "desc": self.description, "cover": url(self.cover), "thumb": thumb(self.cover), "lang": self.language, "featured": self.featured,
            "chapters": [{"title": c.title, "url": c.audio.url, "min": c.minutes, "text": c.lyrics} for c in self.chapters.all() if c.audio],
        }


class Chapter(models.Model):
    audiobook = models.ForeignKey(Audiobook, on_delete=models.CASCADE, related_name="chapters")
    order = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=200)
    audio = models.FileField(upload_to="audiobooks/audio/")
    minutes = models.PositiveSmallIntegerField(default=0, help_text="Length in minutes (optional)")
    lyrics = models.TextField(
        "Read-along text", blank=True,
        help_text="Optional. The words of this chapter for the 'Listen & read' mode. One sentence per line. "
                  "Add times like [01:23] at the start of a line for exact timing; without times the words follow the audio evenly.")

    class Meta:
        ordering = ["order"]


# ---------------------------------------------------------------- comics
class Comic(models.Model):
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    cover = models.ImageField(upload_to="comics/covers/", blank=True)
    language = models.CharField(max_length=5, choices=LANGUAGES, default="sw")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    featured = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return self.title

    def as_dict(self):
        pages = [p.src for p in self.pages.all() if p.src]
        return {"id": self.slug, "title": self.title, "desc": self.description, "lang": self.language,
                "cover": url(self.cover) or (pages[0] if pages else ""), "thumb": thumb(self.cover), "featured": self.featured, "pages": pages}


class ComicPage(models.Model):
    comic = models.ForeignKey(Comic, on_delete=models.CASCADE, related_name="pages")
    order = models.PositiveSmallIntegerField(default=1)
    image = models.ImageField(upload_to="comics/pages/", blank=True)
    # Link to the page picture kept outside the server (the public radis-world-media repo via jsDelivr),
    # so comic pages don't use the 512 MB disk. Used instead of `image` when set.
    image_url = models.URLField(max_length=500, blank=True)

    class Meta:
        ordering = ["order"]

    @property
    def src(self):
        """Page picture as a ~1100px web copy, so a comic opens at once (full-size originals are kept)."""
        if self.image_url:
            return re.sub(r"(radis-world-media(?:@[\w.-]+)?)/comics/", r"\1/comics-web/", self.image_url, count=1)
        return thumb(self.image, 1100) if self.image else ""


# ---------------------------------------------------------------- books (e-books)
class Ebook(models.Model):
    isbn = models.CharField("ISBN", max_length=20, blank=True)
    genre = models.CharField(max_length=80, blank=True)
    publication_year = models.PositiveSmallIntegerField(null=True, blank=True)
    page_count = models.PositiveIntegerField(null=True, blank=True)
    reading_minutes = models.PositiveIntegerField(null=True, blank=True, help_text="Estimated reading time in minutes")

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=120, default="Radi the Storyteller")
    description = models.TextField(blank=True)
    cover = models.ImageField(upload_to="books/covers/", blank=True)
    pdf = models.FileField(upload_to="books/pdf/", blank=True,
                           help_text="Upload the book as a PDF (Word: File → Save as PDF). Or leave empty and type chapters below.")
    # Link to the PDF kept outside the server (the public radis-world-media repo on GitHub Pages),
    # so books don't use the 512 MB disk. Used instead of `pdf` when set.
    pdf_url = models.URLField("PDF link", max_length=500, blank=True,
                              help_text="Optional. A link to the PDF kept elsewhere (used instead of the uploaded file).")
    allow_download = models.BooleanField(default=False, help_text="Show a Download button for the PDF")
    language = models.CharField(max_length=5, choices=LANGUAGES, default="sw")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    featured = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-featured", "-created"]

    def __str__(self):
        return self.title

    def as_dict(self):
        return {"id": self.slug, "title": self.title, "author": self.author, "desc": self.description,
                "cover": url(self.cover), "thumb": thumb(self.cover), "pdf": self.pdf_url or url(self.pdf), "isbn": self.isbn, "genre": self.genre, "publication_year": self.publication_year,
                "page_count": self.page_count, "reading_minutes": self.reading_minutes,
                "dl": self.allow_download and bool(self.pdf_url or self.pdf),
                "lang": self.language, "featured": self.featured,
                "chapters": [{"title": c.title, "text": c.text} for c in self.chapters.all()]}


class BookChapter(models.Model):
    book = models.ForeignKey(Ebook, on_delete=models.CASCADE, related_name="chapters")
    order = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=200, blank=True)
    text = models.TextField()

    class Meta:
        ordering = ["order"]


# ---------------------------------------------------------------- art
ART_KINDS = [("illustration", "Illustration"), ("painting", "Painting"), ("poem", "Poem"),
             ("photo", "Photo"), ("design", "Design"), ("other", "Other")]


class Artwork(models.Model):
    collection = models.CharField(max_length=20, blank=True, choices=[
        ("digital", "Digital Creations"), ("message", "Art with a Message"),
        ("poetry", "Visual Poetry"), ("concept", "Illustrations & Concepts"),
        ("museum", "Museum collection"),
    ])
    creator = models.CharField(max_length=150, blank=True)

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=ART_KINDS, default="illustration")
    image = models.ImageField(upload_to="art/", blank=True, help_text="The artwork (optional for a poem)")
    text = models.TextField(blank=True, help_text="For poems or written pieces")
    description = models.TextField(blank=True)
    language = models.CharField(max_length=5, choices=LANGUAGES, default="sw")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    featured = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-featured", "-created"]

    def __str__(self):
        return self.title

    def as_dict(self):
        return {"id": self.slug, "title": self.title, "kind": self.kind, "collection": self.collection, "creator": self.creator, "image": url(self.image), "thumb": thumb(self.image), "text": self.text,
                "desc": self.description, "lang": self.language, "featured": self.featured}


# ---------------------------------------------------------------- reading music
class MusicTrack(models.Model):
    title = models.CharField(max_length=120, help_text="Name shown on the Music button, e.g. 'Kalimba evening'")
    audio = models.FileField(upload_to="music/", help_text="MP3 file. Only upload music you own or may use.")
    artist = models.CharField(max_length=120, blank=True)
    order = models.PositiveSmallIntegerField(default=1, help_text="Lower numbers play first")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PUBLISHED)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "title"]
        verbose_name = "music track"

    def __str__(self):
        return self.title

    def as_dict(self):
        return {"id": "m%d" % self.pk, "title": self.title, "artist": self.artist, "url": url(self.audio)}


# ---------------------------------------------------------------- notifications
class PushSubscription(models.Model):
    endpoint = models.URLField(max_length=600, unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    lang = models.CharField(max_length=5, choices=LANGUAGES, default="en")
    topics = models.CharField(max_length=200, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    last_sent = models.DateField(null=True, blank=True)
    failures = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return self.endpoint[:60]


# ---------------------------------------------------------------- accounts and visits
SECURITY_QUESTIONS = [
    ("pet", "What was the name of your first pet?"),
    ("town", "In which town were you born?"),
    ("school", "What was the name of your primary school?"),
    ("friend", "What is the name of your best childhood friend?"),
    ("food", "What is your favourite food?"),
    ("teacher", "What was the name of your favourite teacher?"),
]


class Profile(models.Model):
    """Extra details for a site member: avatar and the security question used to reset a forgotten password."""
    user = models.OneToOneField("auth.User", on_delete=models.CASCADE, related_name="profile")
    avatar = models.CharField(max_length=40, blank=True)
    question = models.CharField("Security question", max_length=200,
                                help_text="One of the ready questions (pet, town, school, friend, food, teacher) or the member's own question.")
    answer_hash = models.CharField(max_length=200, editable=False)
    failed = models.PositiveSmallIntegerField(default=0, editable=False)
    locked_until = models.DateTimeField(null=True, blank=True, editable=False)
    data = models.JSONField(default=dict, blank=True, help_text="My list and listening progress, saved from the site.")

    def __str__(self):
        return self.user.username


class SocialLogin(models.Model):
    """A member who signs in with Google or Facebook instead of a password."""
    user = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="social")
    provider = models.CharField(max_length=20)
    uid = models.CharField(max_length=100)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("provider", "uid")

    def __str__(self):
        return f"{self.user.username} ({self.provider})"


class Visit(models.Model):
    """One page view or one opened item. Visitors are counted by a random id in a cookie, not by name."""
    when = models.DateTimeField(auto_now_add=True, db_index=True)
    day = models.DateField(db_index=True)
    visitor = models.CharField(max_length=32, db_index=True)
    user = models.ForeignKey("auth.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="visits")
    path = models.CharField(max_length=200)
    item = models.CharField("Opened", max_length=200, blank=True)
    device = models.CharField(max_length=20, blank=True)
    referrer = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-when"]

    def __str__(self):
        return f"{self.when:%Y-%m-%d %H:%M} {self.item or self.path}"
