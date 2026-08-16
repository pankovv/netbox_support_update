from netbox.plugins import PluginConfig


class DeviceSupportImportConfig(PluginConfig):
    name = "netbox_device_support_import"
    verbose_name = "Device Support Import"
    description = "Import device support data from CSV and XLSX files"
    version = "0.1.0"
    base_url = "device-support-import"
    min_version = "4.3.0"


config = DeviceSupportImportConfig
