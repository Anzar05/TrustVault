
from django.db import transaction

from .models import AuditEvent, AuditChainHead, ZERO_HASH


@transaction.atomic
def record_event(actor, action, document=None, details=None):
    """
    Create an audit event and append it to the hash chain.

    Recreate the chain head if a test database flush
    or another initialization process has removed it.
    """

    AuditChainHead.objects.get_or_create(
        pk=1,
        defaults={
            "last_hash": ZERO_HASH,
            "event_count": 0,
        }
    )

    chain_head = AuditChainHead.objects.select_for_update().get(
        pk=1
    )

    event = AuditEvent(
        actor=actor,
        action=action,
        document=document,
        details=details or {},
        previous_hash=chain_head.last_hash,
    )

    event.save()

    chain_head.last_hash = event.event_hash
    chain_head.event_count += 1

    chain_head.save(
        update_fields=["last_hash", "event_count"]
    )

    return event


@transaction.atomic
def verify_audit_chain():
    """
    Verify every event and the stored chain head.
    """

    try:
        chain_head = AuditChainHead.objects.select_for_update().get(
            pk=1
        )
    except AuditChainHead.DoesNotExist:
        return False

    expected_previous_hash = ZERO_HASH
    verified_count = 0

    events = AuditEvent.objects.order_by("id")

    for event in events:

        if event.previous_hash != expected_previous_hash:
            return False

        calculated_hash = event.calculate_hash()

        if event.event_hash != calculated_hash:
            return False

        expected_previous_hash = event.event_hash
        verified_count += 1

    if verified_count != chain_head.event_count:
        return False

    if expected_previous_hash != chain_head.last_hash:
        return False

    return True
