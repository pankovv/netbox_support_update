import csv
import io
from datetime import date, datetime
from pathlib import Path

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from openpyxl import load_workbook

from dcim.models import Device
from extras.models import CustomField

from .models import ImportLog, ImportRun


TARGET_FIELDS = {
    "serial": "Serial number",
    "support_end_date": "Support end date",
    "support_service_card": "Service Card",
    "support_contract": "Support contract",
    "support_service_type": "Support service type",
    "support_type": "Support type",
    "distributor": "Distributor",
}
TEXT_FIELDS = tuple(
    field for field in TARGET_FIELDS
    if field not in {"serial", "support_end_date"}
)
DATE_FORMATS = ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%m/%d/%Y")


def cell_text(value):
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def deduplicate_headers(values):
    headers, seen = [], set()
    for index, value in enumerate(values, start=1):
        header = cell_text(value) or f"Column {index}"
        base, suffix = header, 2
        while header.casefold() in seen:
            header = f"{base} ({suffix})"
            suffix += 1
        seen.add(header.casefold())
        headers.append(header)
    return headers


def iter_rows(field_file, filename):
    extension = Path(filename).suffix.lower()
    stored_file = hasattr(field_file, "_committed")
    if stored_file:
        field_file.open("rb")
    else:
        field_file.seek(0)
    try:
        if extension == ".csv":
            raw = field_file.read()
            try:
                content = raw.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise ValidationError("CSV must use UTF-8 encoding.") from exc
            try:
                dialect = csv.Sniffer().sniff(
                    content[:8192], delimiters=",;\t|"
                )
            except csv.Error:
                dialect = csv.excel
            yield from csv.reader(io.StringIO(content), dialect)
        elif extension == ".xlsx":
            try:
                workbook = load_workbook(
                    field_file, read_only=True, data_only=True
                )
            except Exception as exc:
                raise ValidationError(
                    "The XLSX file is invalid or corrupted."
                ) from exc
            try:
                yield from workbook.active.iter_rows(values_only=True)
            finally:
                workbook.close()
        else:
            raise ValidationError("Only CSV and XLSX files are supported.")
    finally:
        if stored_file:
            field_file.close()
        else:
            field_file.seek(0)


def preview_file(field_file, filename, limit=5):
    rows = iter(iter_rows(field_file, filename))
    try:
        headers = deduplicate_headers(next(rows))
    except StopIteration as exc:
        raise ValidationError("The uploaded file is empty.") from exc
    samples = []
    for row in rows:
        if any(cell_text(value) for value in row):
            padded = list(row) + [""] * max(0, len(headers) - len(row))
            samples.append([
                cell_text(value) for value in padded[:len(headers)]
            ])
            if len(samples) >= limit:
                break
    if not samples:
        raise ValidationError("The file contains a header but no data rows.")
    return headers, samples


def parse_date(value):
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = cell_text(value)
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(text, date_format).date()
        except ValueError:
            continue
    raise ValidationError(
        f"Invalid date '{text}'. Use YYYY-MM-DD or DD.MM.YYYY."
    )


class ImportProcessor:
    def __init__(self, run_id):
        self.run = ImportRun.objects.get(pk=run_id)
        self.custom_fields = {
            field.name: field
            for field in CustomField.objects.get_for_model(Device).filter(
                name__in=TARGET_FIELDS
            )
        }

    def log(self, level, message, row_number=None, serial=""):
        ImportLog.objects.create(
            run=self.run,
            level=level,
            message=message,
            row_number=row_number,
            serial=serial[:100],
        )

    def execute(self):
        self.run.status = ImportRun.Status.RUNNING
        self.run.save(update_fields=("status",))
        try:
            self.process_rows()
        except Exception as exc:
            self.run.status = ImportRun.Status.FAILED
            self.run.error_message = str(exc)
            self.run.completed = timezone.now()
            self.run.save(update_fields=(
                "status", "error_message", "completed"
            ))
            self.log(ImportLog.Level.ERROR, f"Import failed: {exc}")
            raise
        self.run.status = ImportRun.Status.COMPLETED
        self.run.completed = timezone.now()
        self.run.save(update_fields=("status", "completed"))

    def process_rows(self):
        mapping = self.run.mapping
        rows = iter(iter_rows(
            self.run.source_file, self.run.original_filename
        ))
        try:
            headers = deduplicate_headers(next(rows))
        except StopIteration as exc:
            raise ValidationError("The uploaded file is empty.") from exc
        indexes = {header: index for index, header in enumerate(headers)}
        if "serial" not in mapping or mapping["serial"] not in indexes:
            raise ValidationError("A valid serial column mapping is required.")
        for field, header in mapping.items():
            if field not in TARGET_FIELDS or header not in indexes:
                raise ValidationError(f"Invalid mapping for {field}.")

        for row_number, row in enumerate(rows, start=2):
            if not any(cell_text(value) for value in row):
                continue
            self.run.total_rows += 1
            values = {
                field: row[indexes[header]]
                if indexes[header] < len(row) else ""
                for field, header in mapping.items()
            }
            serial = cell_text(values.get("serial"))
            try:
                self.update_device(serial, values, row_number)
            except ValidationError as exc:
                self.run.error_count += 1
                self.log(
                    ImportLog.Level.ERROR, "; ".join(exc.messages),
                    row_number, serial,
                )
            except Exception as exc:
                self.run.error_count += 1
                self.log(ImportLog.Level.ERROR, str(exc), row_number, serial)
            if self.run.total_rows % 100 == 0:
                self.save_counters()
        self.save_counters()

    def save_counters(self):
        self.run.save(update_fields=(
            "total_rows", "updated_count", "skipped_count", "error_count"
        ))

    @transaction.atomic
    def update_device(self, serial, values, row_number):
        if not serial:
            raise ValidationError("Serial number is empty.")
        matches = Device.objects.filter(serial__iexact=serial)
        count = matches.count()
        if count == 0:
            self.run.skipped_count += 1
            self.log(
                ImportLog.Level.WARNING, "Device was not found.",
                row_number, serial,
            )
            return
        if count > 1:
            raise ValidationError("Multiple devices have this serial number.")
        device = matches.first()
        device.serial = serial
        missing_fields = set(values) - {"serial"} - set(self.custom_fields)
        if missing_fields:
            missing = ", ".join(sorted(missing_fields))
            raise ValidationError(f"Device Custom Fields are missing: {missing}.")
        if "support_end_date" in values:
            parsed_date = parse_date(values["support_end_date"])
            custom_field = self.custom_fields["support_end_date"]
            if parsed_date is None:
                device.custom_field_data["support_end_date"] = None
            elif custom_field.type == "date":
                device.custom_field_data["support_end_date"] = parsed_date.isoformat()
            else:
                device.custom_field_data["support_end_date"] = cell_text(
                    values["support_end_date"]
                )
        for field in TEXT_FIELDS:
            if field not in values:
                continue
            value = cell_text(values[field])
            if len(value) > 200:
                raise ValidationError(
                    f"{TARGET_FIELDS[field]} exceeds 200 characters."
                )
            device.custom_field_data[field] = value
        device.full_clean()
        device.save(update_fields=("serial", "custom_field_data"))
        self.run.updated_count += 1
