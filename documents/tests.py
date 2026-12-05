
from django.test import TransactionTestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

from .models import Document, DocumentShare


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

        test_content = b"TrustVault confidential test content"

        test_file = SimpleUploadedFile(
            "private-note.txt",
            test_content,
            content_type="text/plain"
        )

        self.document = Document.objects.create(
            owner=self.owner,
            title="Private Test Document",
            original_filename="private-note.txt",
            file=test_file,
            file_size=len(test_content)
        )

        self.view_url = reverse(
            "view_document",
            args=[self.document.id]
        )

        self.download_url = reverse(
            "download_document",
            args=[self.document.id]
        )

        self.share_url = reverse(
            "share_document",
            args=[self.document.id]
        )

    def tearDown(self):
        if self.document.file:
            self.document.file.delete(save=False)

        super().tearDown()

    def create_share(self, permission):
        return DocumentShare.objects.create(
            document=self.document,
            shared_by=self.owner,
            shared_with=self.other_user,
            permission=permission
        )

    def revoke_url(self, share):
        return reverse(
            "revoke_document_access",
            args=[self.document.id, share.id]
        )

    # --------------------------------------------------
    # AUTHENTICATION AND OWNER SECURITY TESTS
    # --------------------------------------------------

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

    # --------------------------------------------------
    # DOCUMENT SHARING PERMISSION TESTS
    # --------------------------------------------------

    def test_view_only_recipient_can_view_document(self):
        self.create_share(DocumentShare.Permission.VIEW)

        self.client.force_login(self.other_user)

        response = self.client.get(self.view_url)

        self.assertEqual(response.status_code, 200)

        content = b"".join(response.streaming_content)

        self.assertEqual(
            content,
            b"TrustVault confidential test content"
        )

        response.close()

    def test_view_only_recipient_cannot_download_document(self):
        self.create_share(DocumentShare.Permission.VIEW)

        self.client.force_login(self.other_user)

        response = self.client.get(self.download_url)

        self.assertEqual(response.status_code, 404)

    def test_download_permission_recipient_can_view_document(self):
        self.create_share(DocumentShare.Permission.DOWNLOAD)

        self.client.force_login(self.other_user)

        response = self.client.get(self.view_url)

        self.assertEqual(response.status_code, 200)

        response.close()

    def test_download_permission_recipient_can_download_document(self):
        self.create_share(DocumentShare.Permission.DOWNLOAD)

        self.client.force_login(self.other_user)

        response = self.client.get(self.download_url)

        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])

        content = b"".join(response.streaming_content)

        self.assertEqual(
            content,
            b"TrustVault confidential test content"
        )

        response.close()

    def test_shared_document_appears_in_recipient_document_list(self):
        self.create_share(DocumentShare.Permission.VIEW)

        self.client.force_login(self.other_user)

        response = self.client.get(reverse("document_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Private Test Document")
        self.assertContains(response, "document_owner")
        self.assertContains(response, "View Only")

    def test_non_owner_cannot_open_sharing_page(self):
        self.client.force_login(self.other_user)

        response = self.client.get(self.share_url)

        self.assertEqual(response.status_code, 404)

    def test_owner_can_share_document_with_view_permission(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            self.share_url,
            {
                "shared_with": self.other_user.pk,
                "permission": DocumentShare.Permission.VIEW,
            }
        )

        self.assertRedirects(
            response,
            reverse("document_list")
        )

        share = DocumentShare.objects.get(
            document=self.document,
            shared_with=self.other_user,
            is_active=True
        )

        self.assertEqual(
            share.permission,
            DocumentShare.Permission.VIEW
        )

        self.assertEqual(share.shared_by, self.owner)

    # --------------------------------------------------
    # DOCUMENT REVOCATION SECURITY TESTS
    # --------------------------------------------------

    def test_owner_can_revoke_active_document_share(self):
        share = self.create_share(
            DocumentShare.Permission.DOWNLOAD
        )

        self.client.force_login(self.owner)

        response = self.client.post(
            self.revoke_url(share)
        )

        self.assertRedirects(
            response,
            reverse("document_list")
        )

        share.refresh_from_db()

        self.assertFalse(share.is_active)
        self.assertIsNotNone(share.revoked_at)

    def test_revoked_recipient_cannot_view_old_document_url(self):
        share = self.create_share(
            DocumentShare.Permission.VIEW
        )

        self.client.force_login(self.owner)

        self.client.post(self.revoke_url(share))

        self.client.force_login(self.other_user)

        response = self.client.get(self.view_url)

        self.assertEqual(response.status_code, 404)

    def test_revoked_recipient_cannot_download_old_document_url(self):
        share = self.create_share(
            DocumentShare.Permission.DOWNLOAD
        )

        self.client.force_login(self.owner)

        self.client.post(self.revoke_url(share))

        self.client.force_login(self.other_user)

        response = self.client.get(self.download_url)

        self.assertEqual(response.status_code, 404)

    def test_non_owner_cannot_revoke_document_share(self):
        share = self.create_share(
            DocumentShare.Permission.VIEW
        )

        self.client.force_login(self.other_user)

        response = self.client.post(
            self.revoke_url(share)
        )

        self.assertEqual(response.status_code, 404)

        share.refresh_from_db()

        self.assertTrue(share.is_active)
        self.assertIsNone(share.revoked_at)

    def test_get_request_cannot_revoke_document_share(self):
        share = self.create_share(
            DocumentShare.Permission.VIEW
        )

        self.client.force_login(self.owner)

        response = self.client.get(
            self.revoke_url(share)
        )

        self.assertEqual(response.status_code, 405)

        share.refresh_from_db()

        self.assertTrue(share.is_active)
        self.assertIsNone(share.revoked_at)
