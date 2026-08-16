from django.contrib import admin

from .models import DeviceSupportData, ImportLog, ImportRun


admin.site.register(DeviceSupportData)
admin.site.register(ImportRun)
admin.site.register(ImportLog)
