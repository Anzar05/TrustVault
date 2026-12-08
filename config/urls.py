from django.contrib import admin
from django.urls import path, include
from django.views.generic.base import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),

    # Redirect homepage to login
    path("", RedirectView.as_view(url="/login/", permanent=False)),

    # Account authentication URLs
    path("", include("accounts.urls")),

    # Document management URLs
    path("", include("documents.urls")),
]