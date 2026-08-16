from netbox.plugins import PluginTemplateExtension


class DeviceSupportPanel(PluginTemplateExtension):
    models = ("dcim.device",)

    def right_page(self):
        try:
            support = self.context["object"].support_data
        except AttributeError:
            support = None
        return self.render(
            "netbox_device_support_import/device_panel.html",
            {"support": support},
        )


template_extensions = (DeviceSupportPanel,)
