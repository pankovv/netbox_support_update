from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse

from dcim.models import Device


class DeviceSupportData(models.Model):
    device = models.OneToOneField(
        Device, on_delete=models.CASCADE, related_name="support_data"
    )
    support_end_date = models.DateField(blank=True, null=True)
    support_type = models.CharField(max_length=200, blank=True)
    support_contract = models.CharField(max_length=200, blank=True)
    support_service_type = models.CharField(max_length=200, blank=True)
    distributor = models.CharField(max_length=200, blank=True)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("device__name",)
        verbose_name = "device support data"
        verbose_name_plural = "device support data"

    def __str__(self):
        return f"Support data for {self.device}"


class ImportRun(models.Model):
    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    source_file = models.FileField(
        upload_to="device-support-import/%Y/%m/%d/",
        validators=[FileExtensionValidator(("csv", "xlsx"))],
    )
    original_filename = models.CharField(max_length=255)
    mapping = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.UPLOADED
    )
    total_rows = models.PositiveIntegerField(default=0)
    updated_count = models.PositiveIntegerField(default=0)
    skipped_count = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name="device_support_imports",
    )
    created = models.DateTimeField(auto_now_add=True)
    completed = models.DateTimeField(blank=True, null=True)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ("-created",)

    def __str__(self):
        return f"Import {self.pk}: {self.original_filename}"

    def get_absolute_url(self):
        return reverse(
            "plugins:netbox_device_support_import:run_detail", args=[self.pk]
        )


class ImportLog(models.Model):
    class Level(models.TextChoices):
        INFO = "info", "Info"
        WARNING = "warning", "Warning"
        ERROR = "error", "Error"

    run = models.ForeignKey(ImportRun, on_delete=models.CASCADE, related_name="logs")
    row_number = models.PositiveIntegerField(blank=True, null=True)
    serial = models.CharField(max_length=100, blank=True)
    level = models.CharField(max_length=10, choices=Level.choices)
    message = models.TextField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("id",)
