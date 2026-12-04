
import mimetypes

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404

from .forms import DocumentUploadForm
from .models import Document


@login_required
def document_list(request):
    """
    Display only documents owned by the logged-in user.
    """
    documents = Document.objects.filter(
        owner=request.user
    ).order_by("-uploaded_at")

    return render(
        request,
        "documents/document_list.html",
        {"documents": documents}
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
def view_document(request, document_id):
    """
    Allow only the document owner to view a document.
    """

    document = get_object_or_404(
        Document,
        id=document_id,
        owner=request.user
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
    Allow only the document owner to download a document.
    """

    document = get_object_or_404(
        Document,
        id=document_id,
        owner=request.user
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
