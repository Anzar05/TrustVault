from django.urls import path
from . import views

urlpatterns = [
    path("documents/", views.document_list, name="document_list"),
    path("documents/upload/", views.upload_document, name="upload_document"),
    path(
        "documents/<int:document_id>/share/",
        views.share_document,
        name="share_document",
    ),
    path(
        "documents/<int:document_id>/shares/<int:share_id>/revoke/",
        views.revoke_document_access,
        name="revoke_document_access",
    ),
    path(
        "documents/<int:document_id>/view/",
        views.view_document,
        name="view_document",
    ),
    path(
        "documents/<int:document_id>/download/",
        views.download_document,
        name="download_document",
    ),
]