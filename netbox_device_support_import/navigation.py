from netbox.plugins import PluginMenu, PluginMenuItem


menu = PluginMenu(
    label="Device Support Import",
    icon_class="mdi mdi-file-import-outline",
    groups=((
        "Import",
        (
            PluginMenuItem(
                link="plugins:netbox_device_support_import:upload",
                link_text="Upload CSV/XLSX",
                permissions=("dcim.change_device",),
            ),
            PluginMenuItem(
                link="plugins:netbox_device_support_import:run_list",
                link_text="Import reports",
                permissions=("dcim.change_device",),
            ),
        ),
    ),),
)
