
import mimetypes

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404

from .forms import DocumentUploadForm, DocumentShareForm
from .models import Document, DocumentShare


@login_required
def document_list(request):
    """
    Display owned documents and documents actively shared with the user.
    """

    documents = Document.objects.filter(
        owner=request.user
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
    Upload a document and assign ownership on the server.
    """

    if request.method == "POST":
        form = DocumentUploadForm(request.POST, request.FILES)

        if form.is_valid():
            try:
                with transaction.atomic():
                    document = form.save(commit=False)

                    document.owner = request.user
                    document.original_filename = (
                        request.FILES["file"].name[:255]
                    )
                    document.file_size = request.FILES["file"].size

                    document.save()

                messages.success(
                    request,
                    "Document uploaded successfully."
                )

                return redirect("document_list")

            except Exception:
                messages.error(
                    request,
                    "Upload failed. Please try again."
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
    Only the document owner can share their document.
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

            # Enforce the owner restriction on the server.
            if recipient.pk == document.owner_id:
                raise Http404("Invalid recipient.")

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
                        update_fields=["permission", "shared_by"]
                    )
                else:
                    DocumentShare.objects.create(
                        document=document,
                        shared_by=request.user,
                        shared_with=recipient,
                        permission=permission
                    )

            messages.success(
                request,
                "Document sharing permission saved successfully."
            )

            return redirect("document_list")

    else:
        form = DocumentShareForm(owner=request.user)

    return render(
        request,
        "documents/share_document.html",
        {
            "document": document,
            "form": form,
        }
    )


def get_accessible_document(document_id, user, require_download=False):
    """
    Check current database access for every document request.
    Owners always have access.
    Recipients need an active share with the required permission.
    """

    document = get_object_or_404(
        Document,
        id=document_id
    )

    if document.owner_id == user.pk:
        return document

    share = DocumentShare.objects.filter(
        document=document,
        shared_with=user,
        is_active=True
    ).first()

    if share is None:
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
    Allow the owner and active shared recipients to view a document.
    """

    document = get_accessible_document(
        document_id,
        request.user
    )

    allowed_inline_types = {
        ".pdf": "application/pdf",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".txt": "text/plain",
    }

    extension = (
        "." + document.original_filename.rsplit(".", 1)[-1].lower()
        if "." in document.original_filename
        else ""
    )

    content_type = allowed_inline_types.get(extension)

    if content_type is None:
        raise Http404("This file type cannot be viewed inline.")

    try:
        file_handle = document.file.open("rb")
    except (FileNotFoundError, OSError, ValueError):
        raise Http404("Document file is unavailable.")

    response = FileResponse(
        file_handle,
        as_attachment=False,
        filename=document.original_filename,
        content_type=content_type
    )

    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    response["Content-Security-Policy"] = "sandbox"

    return response


@login_required
def download_document(request, document_id):
    """
    Allow the owner and recipients with download permission to download.
    """

    document = get_accessible_document(
        document_id,
        request.user,
        require_download=True
    )

    try:
        file_handle = document.file.open("rb")
    except (FileNotFoundError, OSError, ValueError):
        raise Http404("Document file is unavailable.")

    content_type = (
        mimetypes.guess_type(document.original_filename)[0]
        or "application/octet-stream"
    )

    response = FileResponse(
        file_handle,
        as_attachment=True,
        filename=document.original_filename,
        content_type=content_type
    )

    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"

    return response
