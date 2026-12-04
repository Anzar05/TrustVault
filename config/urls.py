
from django.contrib import admin
from django.urls import path, include


urlpatterns = [
    path("admin/", admin.site.urls),

    # Account authentication URLs
    path("", include("accounts.urls")),

    # Document management URLs
    path("", include("documents.urls")),
]
