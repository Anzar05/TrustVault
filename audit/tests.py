
from django.test import TestCase
from django.contrib.auth import get_user_model
from documents.models import Document

from audit.models import (
    AuditEvent,
    AuditChainHead,
    ZERO_HASH,
)
from audit.services import (
    record_event,
    verify_audit_chain,
)


class AuditChainTests(TestCase):
    """
    Test audit event creation, hash chaining,
    tamper detection, and append-only protection.
    """

    def setUp(self):
        # Ensure the audit chain head exists.
        AuditChainHead.objects.get_or_create(
            pk=1,
            defaults={
                "last_hash": ZERO_HASH,
                "event_count": 0,
            }
        )

    def test_record_event_creates_valid_hash(self):
        # Create a login audit event.
        event = record_event(
            actor=None,
            action=AuditEvent.Action.LOGIN,
            details={"source": "test"},
        )

        # Check that the event was saved.
        self.assertIsNotNone(event.pk)

        # Check that the event hash is a SHA-256 hash.
        self.assertEqual(len(event.event_hash), 64)

        # Check that the first event starts with ZERO_HASH.
        self.assertEqual(event.previous_hash, ZERO_HASH)

        # Check the chain head.
        chain_head = AuditChainHead.objects.get(pk=1)

        self.assertEqual(chain_head.event_count, 1)
        self.assertEqual(chain_head.last_hash, event.event_hash)

        # Verify the complete chain.
        self.assertTrue(verify_audit_chain())

    def test_multiple_events_are_linked_correctly(self):
        # Create the first event.
        first_event = record_event(
            actor=None,
            action=AuditEvent.Action.LOGIN,
        )

        # Create the second event.
        second_event = record_event(
            actor=None,
            action=AuditEvent.Action.LOGOUT,
        )

        # The second event must reference the first event's hash.
        self.assertEqual(
            second_event.previous_hash,
            first_event.event_hash,
        )

        # Verify the chain.
        self.assertTrue(verify_audit_chain())

        # Check the total event count.
        chain_head = AuditChainHead.objects.get(pk=1)

        self.assertEqual(chain_head.event_count, 2)
        self.assertEqual(chain_head.last_hash, second_event.event_hash)

    def test_modified_event_is_detected(self):
        # Create an event.
        event = record_event(
            actor=None,
            action=AuditEvent.Action.UPLOAD,
            details={"filename": "original.pdf"},
        )

        # Modify the event directly through QuerySet.update().
        # This deliberately bypasses the model's save() protection.
        AuditEvent.objects.filter(pk=event.pk).update(
            details={"filename": "tampered.pdf"}
        )

        # The chain verification must detect the modification.
        self.assertFalse(verify_audit_chain())

    def test_deleted_event_is_detected(self):
        # Create an event.
        event = record_event(
            actor=None,
            action=AuditEvent.Action.LOGIN,
        )

        # Deliberately bypass the model's delete() protection.
        AuditEvent.objects.filter(pk=event.pk).delete()

        # The chain verification must detect the deletion.
        self.assertFalse(verify_audit_chain())

    def test_existing_event_cannot_be_updated(self):
        # Create an event.
        event = record_event(
            actor=None,
            action=AuditEvent.Action.LOGIN,
        )

        # Attempt to modify the saved event.
        event.details = {"modified": True}

        # The model must reject the update.
        with self.assertRaises(ValueError):
            event.save()

    def test_existing_event_cannot_be_deleted(self):
        # Create an event.
        event = record_event(
            actor=None,
            action=AuditEvent.Action.LOGIN,
        )

        # The model must reject deletion.
        with self.assertRaises(ValueError):
            event.delete()

        # Confirm that the event still exists.
        self.assertTrue(
            AuditEvent.objects.filter(pk=event.pk).exists()
        )

    def test_empty_chain_is_valid(self):
        # A newly initialized chain should be valid.
        self.assertTrue(verify_audit_chain())

    def test_chain_head_mismatch_is_detected(self):
        # Create an event.
        record_event(
            actor=None,
            action=AuditEvent.Action.LOGIN,
        )

        # Deliberately corrupt the chain head.
        AuditChainHead.objects.filter(pk=1).update(
            event_count=99
        )

        # Verification must detect the mismatch.
        self.assertFalse(verify_audit_chain())
    def test_audit_chain_remains_valid_after_actor_deletion(self):
        # Get the configured user model.
        User = get_user_model()

        # Create a user.
        user = User.objects.create_user(
            username="audit_test_user",
            password="TestPassword123!"
        )

        # Store the original user ID.
        original_user_id = user.pk

        # Create an audit event for this user.
        event = record_event(
            actor=user,
            action=AuditEvent.Action.LOGIN,
        )

        # Delete the user.
        user.delete()

        # Reload the audit event.
        event.refresh_from_db()

        # The actor relationship should now be NULL.
        self.assertIsNone(event.actor_id)

        # The original actor ID should still be preserved.
        self.assertEqual(
            event.actor_id_snapshot,
            original_user_id,
        )

        # The audit chain must remain valid.
        self.assertTrue(verify_audit_chain())
    def test_audit_chain_remains_valid_after_document_deletion(self):
        # Get the configured user model.
        User = get_user_model()

        # Create a document owner.
        user = User.objects.create_user(
            username="document_audit_user",
            password="TestPassword123!"
        )

        # Create a document record.
        document = Document.objects.create(
            owner=user,
            title="Audit Test Document",
            original_filename="audit-test.txt",
            file="private_documents/audit-test.txt",
            file_size=100,
        )

        # Store the original document ID.
        original_document_id = document.pk

        # Create an audit event for this document.
        event = record_event(
            actor=user,
            action=AuditEvent.Action.UPLOAD,
            document=document,
        )

        # Delete the document.
        document.delete()

        # Reload the audit event.
        event.refresh_from_db()

        # The document relationship should now be NULL.
        self.assertIsNone(event.document_id)

        # The original document ID should remain preserved.
        self.assertEqual(
            event.document_id_snapshot,
            original_document_id,
        )

        # The audit chain must remain valid.
        self.assertTrue(verify_audit_chain())
