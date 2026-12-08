
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models

from .storage_backends import PrivateSupabaseStorage


class PrivateDocumentStorage(FileSystemStorage):
    """
    Legacy storage class retained for existing migration compatibility.
    Current document uploads use PrivateSupabaseStorage.
    """

    def __init__(self, *args, **kwargs):
        kwargs["location"] = settings.PRIVATE_MEDIA_ROOT
        kwargs["base_url"] = "/private-disabled/"
        super().__init__(*args, **kwargs)

    def url(self, name):
        raise NotImplementedError(
            "Private documents cannot be accessed through direct URLs."
        )


# Current document storage: private Supabase bucket.
private_storage = PrivateSupabaseStorage()


def private_document_path(instance, filename):
    """Generate an unpredictable filename for private documents."""
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    return f"private_documents/{uuid.uuid4().hex}.{extension}"


class Document(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_documents",
    )

    title = models.CharField(max_length=200)

    original_filename = models.CharField(max_length=255)

    file = models.FileField(
        upload_to=private_document_path,
        storage=private_storage,
    )

    file_size = models.PositiveBigIntegerField(default=0)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.title


class DocumentShare(models.Model):

    class Permission(models.TextChoices):
        VIEW = "view", "View Only"
        DOWNLOAD = "download", "View and Download"

    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name="shares",
    )

    shared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="document_shares_created",
    )

    shared_with = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="document_shares_received",
    )

    permission = models.CharField(
        max_length=10,
        choices=Permission.choices,
        default=Permission.VIEW,
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["document", "shared_with"],
                condition=models.Q(is_active=True),
                name="unique_active_document_share",
            )
        ]

    def __str__(self):
        return (
            f"{self.document.title} shared with "
            f"{self.shared_with.username} ({self.permission})"
        )
