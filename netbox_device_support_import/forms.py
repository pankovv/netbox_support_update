from pathlib import Path

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError

from .importer import TARGET_FIELDS, preview_file


class UploadForm(forms.Form):
    source_file = forms.FileField(
        label="CSV or XLSX file",
        help_text="The first row must contain column names.",
    )

    def clean_source_file(self):
        uploaded = self.cleaned_data["source_file"]
        if Path(uploaded.name).suffix.lower() not in {".csv", ".xlsx"}:
            raise ValidationError("Only CSV and XLSX files are supported.")
        max_size = getattr(settings, "DATA_UPLOAD_MAX_MEMORY_SIZE", 26214400)
        if uploaded.size > max_size:
            raise ValidationError(f"File exceeds the {max_size // 1048576} MB limit.")
        preview_file(uploaded, uploaded.name, limit=1)
        uploaded.seek(0)
        return uploaded


class MappingForm(forms.Form):
    def __init__(self, *args, headers, **kwargs):
        super().__init__(*args, **kwargs)
        choices = [("", "Do not import")] + [(header, header) for header in headers]
        for field, label in TARGET_FIELDS.items():
            self.fields[field] = forms.ChoiceField(
                label=label, choices=choices, required=(field == "serial")
            )
            aliases = {field.casefold(), label.casefold(), label.replace(" ", "_").casefold()}
            self.fields[field].initial = next(
                (header for header in headers if header.casefold() in aliases), ""
            )

    def clean(self):
        cleaned = super().clean()
        selected = [value for value in cleaned.values() if value]
        if len(selected) != len(set(selected)):
            raise ValidationError("Each source column can be mapped only once.")
        return cleaned

    def mapping(self):
        return {
            field: self.cleaned_data[field]
            for field in TARGET_FIELDS if self.cleaned_data.get(field)
        }
