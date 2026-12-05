
import hashlib
import json

from django.conf import settings
from django.db import models
from django.utils import timezone


ZERO_HASH = "0" * 64


class AuditEvent(models.Model):
    """
    Stores security-related events in an append-only audit trail.
    """

    class Action(models.TextChoices):
        LOGIN = "login", "Login"
        LOGOUT = "logout", "Logout"
        UPLOAD = "upload", "Document Upload"
        SHARE = "share", "Document Share"
        REVOKE = "revoke", "Access Revocation"
        VIEW = "view", "Document View"
        DOWNLOAD = "download", "Document Download"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_events"
    )

    document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_events"
    )

    # Preserve original IDs even if related records are deleted.
    actor_id_snapshot = models.JSONField(
        null=True,
        blank=True,
        editable=False
    )

    document_id_snapshot = models.JSONField(
        null=True,
        blank=True,
        editable=False
    )

    action = models.CharField(
        max_length=20,
        choices=Action.choices
    )

    details = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(
        default=timezone.now,
        editable=False
    )

    previous_hash = models.CharField(
        max_length=64,
        default=ZERO_HASH,
        editable=False
    )

    event_hash = models.CharField(
        max_length=64,
        editable=False
    )

    class Meta:
        ordering = ["id"]

    def calculate_hash(self):
        """
        Calculate SHA-256 using event data and previous hash.
        Use ID snapshots to preserve historical references.
        """

        payload = {
            "actor_id": (
                self.actor_id_snapshot
                if self.actor_id_snapshot is not None
                else self.actor_id
            ),
            "action": self.action,
            "document_id": (
                self.document_id_snapshot
                if self.document_id_snapshot is not None
                else self.document_id
            ),
            "details": self.details,
            "created_at": self.created_at.isoformat(),
            "previous_hash": self.previous_hash,
        }

        serialized_data = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            default=str
        )

        return hashlib.sha256(
            serialized_data.encode("utf-8")
        ).hexdigest()

    def save(self, *args, **kwargs):
        """
        Allow new events only.
        Existing audit records cannot be updated.
        """

        if self.pk is not None:
            raise ValueError(
                "Audit events cannot be modified."
            )

        if not self.created_at:
            self.created_at = timezone.now()

        # Capture the original related IDs before hashing.
        self.actor_id_snapshot = self.actor_id
        self.document_id_snapshot = self.document_id

        self.event_hash = self.calculate_hash()

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """
        Prevent deletion through the model instance.
        """

        raise ValueError(
            "Audit events cannot be deleted."
        )

    def __str__(self):
        return (
            f"{self.action} by "
            f"{self.actor_id_snapshot} at {self.created_at}"
        )


class AuditChainHead(models.Model):
    """
    Stores the latest hash in the audit chain.
    """

    last_hash = models.CharField(
        max_length=64,
        default=ZERO_HASH
    )

    event_count = models.PositiveBigIntegerField(default=0)

    def __str__(self):
        return f"Audit Chain Head ({self.event_count} events)"
