
from django.contrib import admin

from .models import AuditEvent, AuditChainHead


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    # Display important audit information in the list.
    list_display = (
        "id",
        "actor",
        "action",
        "document",
        "created_at",
        "event_hash",
    )

    # Allow filtering by audit action and date.
    list_filter = (
        "action",
        "created_at",
    )

    # Allow searching audit records.
    search_fields = (
        "actor__username",
        "document__title",
        "event_hash",
    )

    # Display records in chronological order.
    ordering = ("id",)

    # Make every field read-only.
    readonly_fields = (
        "actor",
        "action",
        "document",
        "actor_id_snapshot",
        "document_id_snapshot",
        "details",
        "created_at",
        "previous_hash",
        "event_hash",
    )

    # Prevent administrators from adding audit events.
    def has_add_permission(self, request):
        return False

    # Allow staff to inspect records, but not edit them.
    def has_change_permission(self, request, obj=None):
        return request.user.is_staff

    # Prevent deletion through the admin interface.
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AuditChainHead)
class AuditChainHeadAdmin(admin.ModelAdmin):
    # Display the current audit chain status.
    list_display = (
        "id",
        "last_hash",
        "event_count",
    )

    # Make chain information read-only.
    readonly_fields = (
        "last_hash",
        "event_count",
    )

    # Prevent adding chain-head records.
    def has_add_permission(self, request):
        return False

    # Allow staff to inspect the chain head.
    def has_change_permission(self, request, obj=None):
        return request.user.is_staff

    # Prevent deletion of the chain head.
    def has_delete_permission(self, request, obj=None):
        return False
