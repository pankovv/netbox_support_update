from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import ListView

from .forms import MappingForm, UploadForm
from .importer import preview_file
from .jobs import DeviceSupportImportJob
from .models import ImportRun


class DeviceChangePermissionMixin(LoginRequiredMixin, PermissionRequiredMixin):
    permission_required = "dcim.change_device"
    raise_exception = True


class UploadView(DeviceChangePermissionMixin, View):
    def get(self, request):
        return render(
            request, "netbox_device_support_import/upload.html",
            {"form": UploadForm()},
        )

    def post(self, request):
        form = UploadForm(request.POST, request.FILES)
        if not form.is_valid():
            return render(
                request, "netbox_device_support_import/upload.html",
                {"form": form},
            )
        uploaded = form.cleaned_data["source_file"]
        run = ImportRun.objects.create(
            source_file=uploaded,
            original_filename=uploaded.name[:255],
            created_by=request.user,
        )
        return redirect(
            "plugins:netbox_device_support_import:map_columns", pk=run.pk
        )


class MappingView(DeviceChangePermissionMixin, View):
    def get_run(self, request, pk):
        queryset = ImportRun.objects.filter(status=ImportRun.Status.UPLOADED)
        if not request.user.is_superuser:
            queryset = queryset.filter(created_by=request.user)
        return get_object_or_404(queryset, pk=pk)

    def preview(self, run):
        return preview_file(run.source_file, run.original_filename)

    def get(self, request, pk):
        run = self.get_run(request, pk)
        try:
            headers, samples = self.preview(run)
        except ValidationError as exc:
            run.status = ImportRun.Status.FAILED
            run.error_message = "; ".join(exc.messages)
            run.save(update_fields=("status", "error_message"))
            messages.error(request, run.error_message)
            return redirect(run)
        return render(
            request, "netbox_device_support_import/map_columns.html",
            {
                "run": run,
                "form": MappingForm(headers=headers),
                "headers": headers,
                "samples": samples,
            },
        )

    def post(self, request, pk):
        run = self.get_run(request, pk)
        headers, samples = self.preview(run)
        form = MappingForm(request.POST, headers=headers)
        if not form.is_valid():
            return render(
                request, "netbox_device_support_import/map_columns.html",
                {
                    "run": run, "form": form,
                    "headers": headers, "samples": samples,
                },
            )
        run.mapping = form.mapping()
        run.status = ImportRun.Status.QUEUED
        run.save(update_fields=("mapping", "status"))
        DeviceSupportImportJob.enqueue(
            user=request.user, run_id=run.pk, job_timeout=86400
        )
        messages.success(request, f"Import {run.pk} has been queued.")
        return redirect(run)


class RunListView(DeviceChangePermissionMixin, ListView):
    model = ImportRun
    template_name = "netbox_device_support_import/run_list.html"
    paginate_by = 50


class RunDetailView(DeviceChangePermissionMixin, View):
    def get(self, request, pk):
        run = get_object_or_404(
            ImportRun.objects.select_related("created_by"), pk=pk
        )
        return render(
            request, "netbox_device_support_import/run_detail.html",
            {"run": run, "logs": run.logs.all()},
        )
