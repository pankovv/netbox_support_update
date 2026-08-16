from django.urls import path

from . import views


urlpatterns = [
    path("", views.UploadView.as_view(), name="upload"),
    path("runs/", views.RunListView.as_view(), name="run_list"),
    path("runs/<int:pk>/", views.RunDetailView.as_view(), name="run_detail"),
    path("runs/<int:pk>/mapping/", views.MappingView.as_view(), name="map_columns"),
]
