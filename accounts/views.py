
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import render, redirect

from .forms import RegistrationForm

from audit.models import AuditEvent
from audit.services import record_event


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)

            record_event(
                actor=user,
                action=AuditEvent.Action.LOGIN,
                details={"source": "registration"}
            )

            messages.success(
                request,
                "Your TrustVault account was created."
            )

            return redirect("dashboard")

    else:
        form = RegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form}
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            record_event(
                actor=user,
                action=AuditEvent.Action.LOGIN,
                details={"source": "login"}
            )

            messages.success(
                request,
                "Welcome back to TrustVault."
            )

            return redirect("dashboard")

    else:
        form = AuthenticationForm(request)

    return render(
        request,
        "accounts/login.html",
        {"form": form}
    )


@login_required
def logout_view(request):
    if request.method == "POST":

        record_event(
            actor=request.user,
            action=AuditEvent.Action.LOGOUT
        )

        logout(request)

        messages.success(
            request,
            "You have logged out successfully."
        )

        return redirect("login")

    return redirect("dashboard")


@login_required
def dashboard_view(request):
    return render(
        request,
        "accounts/dashboard.html"
    )
