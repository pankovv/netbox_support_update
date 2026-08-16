import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("dcim", "0208_devicerole_uniqueness"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="DeviceSupportData",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("support_end_date", models.DateField(blank=True, null=True)),
                ("support_type", models.CharField(blank=True, max_length=200)),
                ("support_contract", models.CharField(blank=True, max_length=200)),
                ("support_service_type", models.CharField(blank=True, max_length=200)),
                ("distributor", models.CharField(blank=True, max_length=200)),
                ("last_updated", models.DateTimeField(auto_now=True)),
                ("device", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="support_data", to="dcim.device")),
            ],
            options={"verbose_name": "device support data", "verbose_name_plural": "device support data", "ordering": ("device__name",)},
        ),
        migrations.CreateModel(
            name="ImportRun",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("source_file", models.FileField(upload_to="device-support-import/%Y/%m/%d/", validators=[django.core.validators.FileExtensionValidator(("csv", "xlsx"))])),
                ("original_filename", models.CharField(max_length=255)),
                ("mapping", models.JSONField(blank=True, default=dict)),
                ("status", models.CharField(choices=[("uploaded", "Uploaded"), ("queued", "Queued"), ("running", "Running"), ("completed", "Completed"), ("failed", "Failed")], default="uploaded", max_length=20)),
                ("total_rows", models.PositiveIntegerField(default=0)),
                ("updated_count", models.PositiveIntegerField(default=0)),
                ("skipped_count", models.PositiveIntegerField(default=0)),
                ("error_count", models.PositiveIntegerField(default=0)),
                ("created", models.DateTimeField(auto_now_add=True)),
                ("completed", models.DateTimeField(blank=True, null=True)),
                ("error_message", models.TextField(blank=True)),
                ("created_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="device_support_imports", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ("-created",)},
        ),
        migrations.CreateModel(
            name="ImportLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("row_number", models.PositiveIntegerField(blank=True, null=True)),
                ("serial", models.CharField(blank=True, max_length=100)),
                ("level", models.CharField(choices=[("info", "Info"), ("warning", "Warning"), ("error", "Error")], max_length=10)),
                ("message", models.TextField()),
                ("created", models.DateTimeField(auto_now_add=True)),
                ("run", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="logs", to="netbox_device_support_import.importrun")),
            ],
            options={"ordering": ("id",)},
        ),
    ]
