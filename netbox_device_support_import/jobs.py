from netbox.jobs import JobRunner

from .importer import ImportProcessor


class DeviceSupportImportJob(JobRunner):
    class Meta:
        name = "Device support data import"

    def run(self, run_id, *args, **kwargs):
        ImportProcessor(run_id).execute()
