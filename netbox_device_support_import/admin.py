from django.contrib import admin

from .models import ImportLog, ImportRun


admin.site.register(ImportRun)
admin.site.register(ImportLog)
