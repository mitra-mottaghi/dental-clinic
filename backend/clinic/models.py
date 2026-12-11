from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Service(models.Model):
    name = models.CharField("نام خدمت", max_length=100)
    duration_minutes = models.PositiveSmallIntegerField("مدت (دقیقه)")
    is_active = models.BooleanField("فعال", default=True)

    def __str__(self):
        return self.name


class Doctor(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={"role": "doctor"},
        related_name="doctor_profile",
    )
    specialty = models.CharField("تخصص", max_length=100)
    services = models.ManyToManyField(Service, related_name="doctors", blank=True)
    is_active = models.BooleanField("فعال", default=True)

    def __str__(self):
        return f"دکتر {self.user.get_full_name() or self.user.username}"


class WorkingHours(models.Model):
    # weekday مثل پایتون: دوشنبه=0 ... شنبه=5، یکشنبه=6
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name="working_hours")
    weekday = models.PositiveSmallIntegerField("روز هفته")
    start_time = models.TimeField("شروع")
    end_time = models.TimeField("پایان")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")),
                name="working_hours_end_after_start",
            ),
            models.CheckConstraint(
                condition=Q(weekday__gte=0) & Q(weekday__lte=6),
                name="working_hours_valid_weekday",
            ),
        ]
        ordering = ["doctor", "weekday", "start_time"]

    def __str__(self):
        return f"{self.doctor} - روز {self.weekday}: {self.start_time}-{self.end_time}"
