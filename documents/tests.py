
from django.test import TransactionTestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from .models import Document


User = get_user_model()


class DocumentSecurityTests(TransactionTestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="document_owner",
            password="OwnerPass123!"
        )

        self.other_user = User.objects.create_user(
            username="other_user",
            password="OtherPass123!"
        )

        test_file = SimpleUploadedFile(
            "private-note.txt",
            b"TrustVault confidential test content",
            content_type="text/plain"
        )

        self.document = Document.objects.create(
            owner=self.owner,
            title="Private Test Document",
            original_filename="private-note.txt",
            file=test_file,
            file_size=len(b"TrustVault confidential test content")
        )

        self.view_url = reverse(
            "view_document",
            args=[self.document.id]
        )

        self.download_url = reverse(
            "download_document",
            args=[self.document.id]
        )

    def tearDown(self):
        if self.document.file:
            self.document.file.delete(save=False)

        super().tearDown()

    def test_unauthenticated_user_cannot_view_document(self):
        response = self.client.get(self.view_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_unauthenticated_user_cannot_download_document(self):
        response = self.client.get(self.download_url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_owner_can_view_own_document(self):
        self.client.force_login(self.owner)

        response = self.client.get(self.view_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain")
        self.assertIn("inline", response["Content-Disposition"])

        content = b"".join(response.streaming_content)

        self.assertEqual(
            content,
            b"TrustVault confidential test content"
        )

        response.close()

    def test_owner_can_download_own_document(self):
        self.client.force_login(self.owner)

        response = self.client.get(self.download_url)

        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])

        content = b"".join(response.streaming_content)

        self.assertEqual(
            content,
            b"TrustVault confidential test content"
        )

        response.close()

    def test_other_user_cannot_view_document(self):
        self.client.force_login(self.other_user)

        response = self.client.get(self.view_url)

        self.assertEqual(response.status_code, 404)

    def test_other_user_cannot_download_document(self):
        self.client.force_login(self.other_user)

        response = self.client.get(self.download_url)

        self.assertEqual(response.status_code, 404)

    def test_document_list_does_not_show_another_users_document(self):
        self.client.force_login(self.other_user)

        response = self.client.get(reverse("document_list"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Private Test Document")
