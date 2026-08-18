# NetBox Device Support Import

A NetBox 4.3 plugin for updating device support metadata from CSV and XLSX
files. The standard `Device.serial` field is the lookup key. Support values are stored in standard NetBox Custom Fields assigned to the
`Device` model. The plugin creates any missing fields during migration and does
not modify NetBox core models.

## Features

- two-step upload and interactive column mapping;
- UTF-8 CSV (comma, semicolon, tab, or pipe) and XLSX support;
- background processing with NetBox `JobRunner`/RQ;
- case-insensitive serial lookup and no device creation;
- row validation and persistent updated/skipped/error report;
- import access restricted to users with `dcim.change_device`;
- values displayed and editable through the standard Device Custom Fields UI.

Mapped blank cells clear the corresponding support field. Unmapped fields are
left unchanged. Supported date formats are `YYYY-MM-DD`, `DD.MM.YYYY`,
`DD/MM/YYYY`, and `MM/DD/YYYY`. A serial that matches zero devices is skipped;
a serial that matches multiple devices is reported as an error.

## Installation

```bash
sudo /opt/netbox/venv/bin/pip install /home/pus/netbox-device-support-import
```

Add the plugin to `/opt/netbox/netbox/netbox/configuration.py`:

```python
PLUGINS = [
    # existing plugins...
    "netbox_device_support_import",
]
```

Then run:

```bash
sudo /opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py migrate
sudo /opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py collectstatic --no-input
sudo systemctl restart netbox netbox-rq
```

Grant the **Can change device** permission (`dcim.change_device`) to the
**Device Editor** group. Users without this permission receive HTTP 403 and do
not see the import menu.

Open **Plugins → Device Support Import → Upload CSV/XLSX**.

## Expected columns

Column names are arbitrary because the GUI maps them. Available targets are:

- `serial` (required lookup key);
- `support_end_date`;
- `support_service_card`;
- `support_contract`;
- `support_service_type`;
- `support_type`;
- `distributor`.

## Checks

```bash
python3 -m compileall -q netbox_device_support_import
```
