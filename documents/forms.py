
from pathlib import Path

from django import forms
from django.contrib.auth import get_user_model

from .models import Document, DocumentShare


User = get_user_model()


class DocumentUploadForm(forms.ModelForm):

    MAX_FILE_SIZE = 10 * 1024 * 1024

    ALLOWED_EXTENSIONS = {
        ".pdf",
        ".docx",
        ".xlsx",
        ".txt",
        ".jpg",
        ".jpeg",
        ".png",
    }

    class Meta:
        model = Document
        fields = ["title", "file"]

    def clean_file(self):
        uploaded_file = self.cleaned_data.get("file")

        if not uploaded_file:
            raise forms.ValidationError("Please select a file.")

        extension = Path(uploaded_file.name).suffix.lower()

        if extension not in self.ALLOWED_EXTENSIONS:
            raise forms.ValidationError(
                "Unsupported file type. Allowed: PDF, DOCX, XLSX, TXT, JPG and PNG."
            )

        if uploaded_file.size > self.MAX_FILE_SIZE:
            raise forms.ValidationError(
                "File size must not exceed 10 MB."
            )

        if uploaded_file.size == 0:
            raise forms.ValidationError(
                "Empty files are not allowed."
            )

        return uploaded_file


class DocumentShareForm(forms.Form):

    shared_with = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label="Select recipient",
        empty_label="Choose a registered user"
    )

    permission = forms.ChoiceField(
        choices=DocumentShare.Permission.choices,
        label="Access permission"
    )

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)

        if owner is not None:
            self.fields["shared_with"].queryset = (
                User.objects.exclude(
                    pk=owner.pk
                ).order_by("username")
            )
