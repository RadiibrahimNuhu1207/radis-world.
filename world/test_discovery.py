from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .models import Artwork, Comic, Ebook


class DiscoveryTests(TestCase):
    def test_metadata_is_optional_and_serialized(self):
        book = Ebook.objects.create(title="Legacy", slug="legacy")
        self.assertEqual(book.as_dict()["isbn"], "")
        book.isbn = "9780000000002"
        book.reading_minutes = 30
        book.save()
        self.assertEqual(book.as_dict()["reading_minutes"], 30)
        art = Artwork.objects.create(title="Sky", slug="sky", creator="Artist")
        self.assertEqual(art.as_dict()["collection"], "")
        self.assertEqual(art.as_dict()["creator"], "Artist")

    def test_catalogue_respects_permissions(self):
        Ebook.objects.create(title="Visible title", slug="visible", isbn="9780000000002")
        Comic.objects.create(title="Restricted title", slug="hidden")
        user = get_user_model().objects.create(username="reviewer", is_staff=True)
        user.user_permissions.add(Permission.objects.get(codename="view_ebook", content_type__app_label="world"))
        self.client.force_login(user)
        url = reverse("admin:world_catalogue")
        response = self.client.get(url)
        self.assertContains(response, "Visible title")
        self.assertNotContains(response, "Restricted title")
        self.assertContains(self.client.get(url, {"q": "9780000000002"}), "Visible title")
        self.assertNotContains(self.client.get(url, {"kind": "comic"}), "Restricted title")
        user.is_superuser = True
        user.save()
        self.assertContains(self.client.get(url), "Restricted title")
