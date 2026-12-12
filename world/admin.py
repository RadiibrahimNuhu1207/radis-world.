import json
import urllib.parse
import urllib.request

from django import forms
from django.contrib import admin, messages
from django.utils.html import format_html

from .models import (Artwork, Audiobook, BookChapter, Chapter, Ebook, Comic, ComicPage, HistoryEntry, HistoryIllustration, HistoryTranslation, Narration,
                     MusicTrack, PushSubscription, Status, Video)

admin.site.site_header = "Radi's World — Admin"
admin.site.site_title = "Radi's World"
admin.site.index_title = "Stories, history, books, audiobooks, comics and art"


@admin.action(description="Publish selected")
def publish(modeladmin, request, qs):
    qs.update(status=Status.PUBLISHED)


@admin.action(description="Generate cover with AI (up to 3 at a time)")
def ai_cover(modeladmin, request, qs):
    from .ai_cover import AICoverError, make_cover
    done = 0
    for obj in qs[:3]:
        try:
            make_cover(obj); done += 1
        except AICoverError as e:
            modeladmin.message_user(request, f"{obj}: {e}", messages.ERROR)
            break
    if done:
        modeladmin.message_user(request, f"Created {done} new cover(s). Open the item to see it.", messages.SUCCESS)


@admin.action(description="Move selected back to draft")
def unpublish(modeladmin, request, qs):
    qs.update(status=Status.DRAFT)


# ---------------------------------------------------------------- history
class TranslationInline(admin.StackedInline):
    model = HistoryTranslation
    extra = 0
    verbose_name_plural = "Translations — Kiswahili, Français, العربية, 한국어, 日本語, 中文, Español"


class IllustrationInline(admin.StackedInline):
    model = HistoryIllustration
    extra = 0
    fields = ("image", "caption", "alt_text", "after_heading", "order")
    ordering = ("order",)
    verbose_name_plural = "Inline article illustrations — add images between relevant sections"


class NarrationInline(admin.TabularInline):
    model = Narration
    extra = 0
    verbose_name_plural = "Narrations — upload a voice recording per language (female / male / child)"


@admin.register(HistoryEntry)
class HistoryEntryAdmin(admin.ModelAdmin):
    inlines = [TranslationInline, IllustrationInline, NarrationInline]
    list_display = ("year_col", "title", "topic", "region", "status", "featured", "langs", "voices")
    list_display_links = ("title",)
    list_editable = ("status", "featured")
    list_filter = ("status", "topic", "region", "featured")
    search_fields = ("title", "text", "place", "slug")
    prepopulated_fields = {"slug": ("title",)}
    actions = [publish, unpublish, ai_cover]
    fieldsets = (
        ("When", {"fields": (("year", "circa", "undated"), ("month", "day"))}),
        ("Story (English)", {"fields": ("title", "slug", "place", "text", "topic", "region", "sources")}),
        ("Publishing", {"fields": ("status", "featured")}),
        ("Artwork", {"fields": ("artwork",)}),
        ("Video", {"fields": (("image_vertical", "image_horizontal"), ("video_vertical", "video_horizontal"))}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("translations", "narrations")

    @admin.display(description="Year", ordering="year")
    def year_col(self, o):
        y = f"{abs(o.year)} BCE" if o.year < 0 else str(o.year)
        return ("c. " if o.circa else "") + y

    @admin.display(description="Languages")
    def langs(self, o):
        return " ".join(["EN"] + sorted(t.lang.upper() for t in o.translations.all()))

    @admin.display(description="Voices")
    def voices(self, o):
        return ", ".join(f"{n.lang}/{n.voice}" for n in o.narrations.all()) or "—"


# ---------------------------------------------------------------- videos
class VideoForm(forms.ModelForm):
    youtube_id = forms.CharField(label="YouTube link or id", help_text="Paste the full link, e.g. https://youtu.be/abc123XYZ00")

    class Meta:
        model = Video
        fields = "__all__"

    def clean_youtube_id(self):
        vid = Video.extract_id(self.cleaned_data["youtube_id"])
        if not vid:
            raise forms.ValidationError("That doesn't look like a YouTube link.")
        return vid


def oembed_title(video_id):
    """Fetch the video title from YouTube (no API key needed). Returns '' if YouTube can't be reached."""
    try:
        q = urllib.parse.urlencode({"url": f"https://www.youtube.com/watch?v={video_id}", "format": "json"})
        with urllib.request.urlopen(f"https://www.youtube.com/oembed?{q}", timeout=8) as r:
            return json.loads(r.read().decode()).get("title", "")
    except Exception:
        return ""


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    form = VideoForm
    list_display = ("thumb", "title", "topic", "kind", "language", "published", "status", "featured")
    list_display_links = ("title",)
    list_editable = ("topic", "kind", "status", "featured")
    list_filter = ("topic", "kind", "language", "status")
    search_fields = ("title", "description", "youtube_id")
    actions = [publish, unpublish]

    @admin.display(description="")
    def thumb(self, o):
        return format_html('<img src="https://i.ytimg.com/vi/{}/mqdefault.jpg" style="height:45px;border-radius:4px">', o.youtube_id)

    def save_model(self, request, obj, form, change):
        if not obj.title:
            obj.title = oembed_title(obj.youtube_id)
            if not obj.title:
                messages.warning(request, "Couldn't fetch the title from YouTube — please type it in.")
        super().save_model(request, obj, form, change)


# ---------------------------------------------------------------- audiobooks & comics
class ChapterInline(admin.StackedInline):
    model = Chapter
    extra = 1
    fields = (("order", "title", "minutes"), "audio", "lyrics")


@admin.register(Audiobook)
class AudiobookAdmin(admin.ModelAdmin):
    inlines = [ChapterInline]
    list_display = ("title", "author", "language", "status", "featured", "chapter_count")
    list_editable = ("status", "featured")
    prepopulated_fields = {"slug": ("title",)}
    actions = [publish, unpublish, ai_cover]

    @admin.display(description="Chapters")
    def chapter_count(self, o):
        return o.chapters.count()


class ComicPageInline(admin.TabularInline):
    model = ComicPage
    extra = 3


@admin.register(Comic)
class ComicAdmin(admin.ModelAdmin):
    inlines = [ComicPageInline]
    list_display = ("title", "language", "status", "featured", "page_count")
    list_editable = ("status", "featured")
    prepopulated_fields = {"slug": ("title",)}
    actions = [publish, unpublish, ai_cover]

    @admin.display(description="Pages")
    def page_count(self, o):
        return o.pages.count()


@admin.register(PushSubscription)
class PushSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("created", "lang", "topics", "last_sent", "failures")
    readonly_fields = ("endpoint", "p256dh", "auth", "created", "last_sent", "failures")


# ---------------------------------------------------------------- books + art
class BookChapterInline(admin.StackedInline):
    model = BookChapter
    extra = 0


@admin.register(Ebook)
class EbookAdmin(admin.ModelAdmin):
    inlines = [BookChapterInline]
    list_display = ("title", "author", "language", "has_pdf", "status", "featured")
    list_editable = ("status", "featured")
    prepopulated_fields = {"slug": ("title",)}
    actions = [publish, unpublish, ai_cover]

    @admin.display(boolean=True, description="PDF")
    def has_pdf(self, o):
        return bool(o.pdf_url or o.pdf)


@admin.register(MusicTrack)
class MusicTrackAdmin(admin.ModelAdmin):
    list_display = ("title", "artist", "order", "status")
    list_editable = ("order", "status")
    search_fields = ("title", "artist")


@admin.register(Artwork)
class ArtworkAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "language", "status", "featured", "thumb")
    list_editable = ("status", "featured")
    list_filter = ("kind", "status")
    prepopulated_fields = {"slug": ("title",)}
    actions = [publish, unpublish]

    @admin.display(description="")
    def thumb(self, o):
        return format_html('<img src="{}" style="height:40px;border-radius:4px">', o.image.url) if o.image else ""


# ---------------------------------------------------------------- members and visitors
from datetime import timedelta

from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.db.models import Count
from django.templatetags.static import static
from django.utils import timezone

from .models import Profile, SocialLogin, Visit


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    fields = ("avatar", "question")
    readonly_fields = ("avatar", "question")
    verbose_name_plural = "Profile (avatar and security question; the answer is stored scrambled and cannot be read)"


class SocialInline(admin.TabularInline):
    model = SocialLogin
    extra = 0
    fields = ("provider", "created")
    readonly_fields = ("provider", "created")
    can_delete = False
    verbose_name_plural = "Signs in with"


admin.site.unregister(User)


@admin.register(User)
class MemberAdmin(BaseUserAdmin):
    inlines = [ProfileInline, SocialInline]
    list_display = ("pic", "username", "date_joined", "last_login", "visit_count", "is_staff")
    list_display_links = ("pic", "username")
    ordering = ("-date_joined",)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("profile").annotate(n_visits=Count("visits"))

    @admin.display(description="")
    def pic(self, u):
        p = getattr(u, "profile", None)
        if p and p.avatar:
            return format_html('<img src="{}" style="width:36px;height:36px;border-radius:8px;object-fit:cover">', static(f"world/avatars/{p.avatar}.webp"))
        return "—"

    @admin.display(description="Visits", ordering="n_visits")
    def visit_count(self, u):
        return u.n_visits


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ("when", "item_or_page", "who", "device", "referrer")
    list_filter = ("day", "device")
    search_fields = ("item", "path", "user__username", "referrer")
    date_hierarchy = "day"
    list_per_page = 100

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description="Page or item")
    def item_or_page(self, v):
        return v.item or v.path

    @admin.display(description="Who")
    def who(self, v):
        return v.user.username if v.user else f"Guest {v.visitor[:6]}"

    def changelist_view(self, request, extra_context=None):
        today = timezone.localdate()
        def people(since):
            return Visit.objects.filter(day__gte=since).values("visitor").distinct().count()
        def views(since):
            return Visit.objects.filter(day__gte=since, item="").count()
        stats = [("Today", today), ("Last 7 days", today - timedelta(days=6)), ("Last 30 days", today - timedelta(days=29))]
        top = (Visit.objects.filter(day__gte=today - timedelta(days=29)).exclude(item="")
               .values("item").annotate(n=Count("id")).order_by("-n")[:10])
        extra_context = {**(extra_context or {}),
                         "stats": [(label, people(d), views(d)) for label, d in stats],
                         "members": User.objects.filter(is_staff=False).count(),
                         "top": top}
        return super().changelist_view(request, extra_context)
