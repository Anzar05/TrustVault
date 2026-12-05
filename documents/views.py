
import mimetypes

from django.db import transaction
from django.db.models import Prefetch
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import DocumentUploadForm, DocumentShareForm
from .models import Document, DocumentShare

from audit.models import AuditEvent
from audit.services import record_event


@login_required
def document_list(request):
    """
    Display documents owned by the user and documents
    actively shared with the user.
    """

    documents = Document.objects.filter(
        owner=request.user
    ).prefetch_related(
        Prefetch(
            "shares",
            queryset=DocumentShare.objects.filter(
                is_active=True
            ).select_related("shared_with"),
            to_attr="active_shares",
        )
    ).order_by("-uploaded_at")

    shared_documents = DocumentShare.objects.filter(
        shared_with=request.user,
        is_active=True
    ).select_related(
        "document",
        "document__owner"
    ).order_by("-created_at")

    return render(
        request,
        "documents/document_list.html",
        {
            "documents": documents,
            "shared_documents": shared_documents,
        }
    )


@login_required
def upload_document(request):
    """
    Allow authenticated users to upload private documents.
    Record the upload in the same transaction.
    """

    if request.method == "POST":
        form = DocumentUploadForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():
            try:
                with transaction.atomic():
                    document = form.save(commit=False)
                    document.owner = request.user

                    uploaded_file = request.FILES["file"]

                    document.original_filename = uploaded_file.name
                    document.file_size = uploaded_file.size

                    document.save()

                    record_event(
                        actor=request.user,
                        action=AuditEvent.Action.UPLOAD,
                        document=document,
                        details={
                            "filename": document.original_filename,
                            "file_size": document.file_size,
                        }
                    )

                messages.success(
                    request,
                    "Document uploaded successfully."
                )

                return redirect("document_list")

            except Exception:
                messages.error(
                    request,
                    "The document could not be uploaded. Please try again."
                )

    else:
        form = DocumentUploadForm()

    return render(
        request,
        "documents/upload_document.html",
        {"form": form}
    )


@login_required
def share_document(request, document_id):
    """
    Allow only the document owner to share a document.
    Record successful sharing in the same transaction.
    """

    document = get_object_or_404(
        Document,
        id=document_id,
        owner=request.user
    )

    if request.method == "POST":
        form = DocumentShareForm(
            request.POST,
            owner=request.user
        )

        if form.is_valid():
            recipient = form.cleaned_data["shared_with"]
            permission = form.cleaned_data["permission"]

            if recipient == request.user:
                form.add_error(
                    "shared_with",
                    "You cannot share a document with yourself."
                )

            else:
                try:
                    with transaction.atomic():
                        existing_share = DocumentShare.objects.filter(
                            document=document,
                            shared_with=recipient,
                            is_active=True
                        ).first()

                        if existing_share:
                            existing_share.permission = permission
                            existing_share.shared_by = request.user

                            existing_share.save(
                                update_fields=[
                                    "permission",
                                    "shared_by"
                                ]
                            )

                        else:
                            DocumentShare.objects.create(
                                document=document,
                                shared_by=request.user,
                                shared_with=recipient,
                                permission=permission,
                            )

                        record_event(
                            actor=request.user,
                            action=AuditEvent.Action.SHARE,
                            document=document,
                            details={
                                "recipient_id": recipient.pk,
                                "recipient_username": recipient.username,
                                "permission": permission,
                            }
                        )

                    messages.success(
                        request,
                        f"Document shared with {recipient.username}."
                    )

                    return redirect("document_list")

                except Exception:
                    messages.error(
                        request,
                        "Sharing failed. Please try again."
                    )

    else:
        form = DocumentShareForm(owner=request.user)

    return render(
        request,
        "documents/share_document.html",
        {
            "form": form,
            "document": document,
        }
    )


def get_accessible_document(
    document_id,
    user,
    require_download=False
):
    """
    Check whether a user has permission to access a document.

    The owner always has access.
    Other users require an active share.
    Download requires explicit download permission.
    """

    document = get_object_or_404(
        Document,
        id=document_id
    )

    if document.owner_id == user.id:
        return document

    share = DocumentShare.objects.filter(
        document=document,
        shared_with=user,
        is_active=True
    ).first()

    if not share:
        raise Http404("Document not found.")

    if (
        require_download
        and share.permission != DocumentShare.Permission.DOWNLOAD
    ):
        raise Http404("Document not found.")

    return document


@login_required
def view_document(request, document_id):
    """
    Allow owners and authorized recipients to view documents.
    Record each authorized view.
    """

    document = get_accessible_document(
        document_id,
        request.user,
        require_download=False
    )

    allowed_content_types = {
        "application/pdf",
        "image/jpeg",
        "image/png",
        "text/plain",
    }

    content_type, _ = mimetypes.guess_type(
        document.original_filename
    )

    if content_type not in allowed_content_types:
        raise Http404(
            "This file type cannot be viewed in the browser."
        )

    record_event(
        actor=request.user,
        action=AuditEvent.Action.VIEW,
        document=document,
        details={
            "filename": document.original_filename,
        },
    )

    file_handle = document.file.open("rb")

    response = FileResponse(
        file_handle,
        content_type=content_type,
    )

    response["Content-Disposition"] = (
        f'inline; filename="{document.original_filename}"'
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    response["Content-Security-Policy"] = "sandbox"

    return response


@login_required
def download_document(request, document_id):
    """
    Allow only owners and recipients with download permission
    to download documents. Record each authorized download request.
    """

    document = get_accessible_document(
        document_id,
        request.user,
        require_download=True
    )

    record_event(
        actor=request.user,
        action=AuditEvent.Action.DOWNLOAD,
        document=document,
        details={
            "filename": document.original_filename,
        },
    )

    file_handle = document.file.open("rb")

    response = FileResponse(
        file_handle,
        content_type="application/octet-stream",
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{document.original_filename}"'
    )

    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"

    return response


@login_required
@require_POST
def revoke_document_access(request, document_id, share_id):
    """
    Allow only the document owner to revoke an active share.

    Preserve the share record and revocation timestamp.
    Record revocation in the same database transaction.
    """

    with transaction.atomic():
        share = get_object_or_404(
            DocumentShare.objects.select_for_update(),
            id=share_id,
            document_id=document_id,
            document__owner=request.user,
            is_active=True
        )

        share.is_active = False
        share.revoked_at = timezone.now()

        share.save(
            update_fields=[
                "is_active",
                "revoked_at"
            ]
        )

        record_event(
            actor=request.user,
            action=AuditEvent.Action.REVOKE,
            document=share.document,
            details={
                "recipient_id": share.shared_with_id,
                "recipient_username": share.shared_with.username,
                "permission": share.permission,
            }
        )

    messages.success(
        request,
        f"Access revoked for {share.shared_with.username}."
    )

    return redirect("document_list")
