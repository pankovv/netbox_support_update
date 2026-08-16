from django.db import migrations


FIELD_DEFINITIONS = {
    "support_end_date": "Support end date",
    "support_type": "Support type",
    "support_contract": "Support contract",
    "support_service_type": "Support service type",
    "distributor": "Distributor",
}


def migrate_to_custom_fields(apps, schema_editor):
    CustomField = apps.get_model("extras", "CustomField")
    ObjectType = apps.get_model("core", "ObjectType")
    Device = apps.get_model("dcim", "Device")
    DeviceSupportData = apps.get_model(
        "netbox_device_support_import", "DeviceSupportData"
    )
    device_type = ObjectType.objects.get(app_label="dcim", model="device")

    custom_fields = {}
    for name, label in FIELD_DEFINITIONS.items():
        custom_field, _ = CustomField.objects.get_or_create(
            name=name,
            defaults={
                "type": "text",
                "label": label,
                "group_name": "Support",
                "description": "Managed by Device Support Import",
            },
        )
        custom_field.object_types.add(device_type)
        custom_fields[name] = custom_field

    for support in DeviceSupportData.objects.all().iterator():
        device = Device.objects.get(pk=support.device_id)
        data = dict(device.custom_field_data or {})
        if support.support_end_date:
            date_value = support.support_end_date
            if custom_fields["support_end_date"].type == "date":
                data["support_end_date"] = date_value.isoformat()
            else:
                data["support_end_date"] = date_value.strftime("%d.%m.%Y")
        data.update({
            "support_type": support.support_type,
            "support_contract": support.support_contract,
            "support_service_type": support.support_service_type,
            "distributor": support.distributor,
        })
        device.custom_field_data = data
        device.save(update_fields=("custom_field_data",))


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0015_remove_redundant_indexes"),
        ("extras", "0129_fix_script_paths"),
        ("netbox_device_support_import", "0001_initial"),
    ]
    operations = [
        migrations.RunPython(migrate_to_custom_fields, migrations.RunPython.noop),
        migrations.DeleteModel(name="DeviceSupportData"),
    ]
