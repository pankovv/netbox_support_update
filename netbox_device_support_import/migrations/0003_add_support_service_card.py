from django.db import migrations


def add_support_service_card(apps, schema_editor):
    CustomField = apps.get_model("extras", "CustomField")
    ObjectType = apps.get_model("core", "ObjectType")

    device_type = ObjectType.objects.get(app_label="dcim", model="device")
    custom_field, _ = CustomField.objects.get_or_create(
        name="support_service_card",
        defaults={
            "type": "text",
            "label": "Service Card",
            "group_name": "Support",
            "description": "Managed by Device Support Import",
        },
    )
    custom_field.object_types.add(device_type)


class Migration(migrations.Migration):
    dependencies = [
        ("netbox_device_support_import", "0002_move_support_data_to_custom_fields"),
    ]
    operations = [
        migrations.RunPython(add_support_service_card, migrations.RunPython.noop),
    ]
