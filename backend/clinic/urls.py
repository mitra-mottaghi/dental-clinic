from django.urls import path

from .views import DoctorListView, ServiceListView

urlpatterns = [
    # GET /api/services/ ← لیست خدمات
    path("services/", ServiceListView.as_view(), name="service-list"),

    # GET /api/doctors/ ← لیست دکترها (و با ?service=ID فیلتر می‌شود)
    path("doctors/", DoctorListView.as_view(), name="doctor-list"),
]