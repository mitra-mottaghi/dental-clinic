from datetime import timedelta

from django.conf import settings
from django.db import models

from clinic.models import Doctor, Service


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید"
        CONFIRMED = "confirmed", "تأیید شده"
        CANCELLED = "cancelled", "لغو شده"
        COMPLETED = "completed", "انجام شده"

    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        limit_choices_to={"role": "patient"},
        related_name="appointments",
    )
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT, related_name="appointments")
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    start_at = models.DateTimeField("شروع")
    end_at = models.DateTimeField("پایان", editable=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["start_at"]
        indexes = [models.Index(fields=["doctor", "start_at"])]

    def save(self, *args, **kwargs):
        self.end_at = self.start_at + timedelta(minutes=self.service.duration_minutes)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.patient} - {self.doctor} - {self.start_at:%Y-%m-%d %H:%M}"
