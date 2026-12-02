import uuid
from django.db import models
from django.db.models import Q, F

class Device(models.Model):
    DEVICE_TYPES=[("TF6","TF6"),("TF6S","TF6S")]
    LOCATION_TYPES=[("GPS","GPS"),("WIFI","WIFI"),("CELL","CELL")]
    POWER_SOURCES=[("BATTERY","BATTERY"),("EXTERNAL","EXTERNAL")]
    MOVEMENT=[("MOVING","MOVING"),("IDLE","IDLE")]
    STATUS=[("AVAILABLE","AVAILABLE"),("IN_TRIP","IN_TRIP"),("MAINTENANCE","MAINTENANCE")]
    id=models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device_id=models.CharField(max_length=30, unique=True)
    device_name=models.CharField(max_length=100)
    device_type=models.CharField(max_length=10, choices=DEVICE_TYPES)
    serial_number=models.CharField(max_length=30, unique=True)
    imei=models.CharField(max_length=15, unique=True)
    iccid=models.CharField(max_length=20, unique=True)
    manufacturer=models.CharField(max_length=80)
    model_number=models.CharField(max_length=40)
    hardware_version=models.CharField(max_length=20)
    firmware_version=models.CharField(max_length=20)
    battery_percentage=models.SmallIntegerField()
    signal_strength=models.SmallIntegerField()
    temperature=models.DecimalField(max_digits=5, decimal_places=2)
    humidity=models.DecimalField(max_digits=5, decimal_places=2)
    latitude=models.DecimalField(max_digits=9, decimal_places=6)
    longitude=models.DecimalField(max_digits=9, decimal_places=6)
    location_type=models.CharField(max_length=10, choices=LOCATION_TYPES)
    power_source=models.CharField(max_length=10, choices=POWER_SOURCES)
    is_charging=models.BooleanField()
    is_online=models.BooleanField()
    movement_status=models.CharField(max_length=10, choices=MOVEMENT)
    device_status=models.CharField(max_length=15, choices=STATUS)
    sampling_interval=models.IntegerField()
    upload_interval=models.IntegerField()
    last_reported_at=models.DateTimeField()
    manufactured_on=models.DateField()
    registered_on=models.DateField()
    contact_email=models.EmailField(max_length=254)
    contact_phone=models.CharField(max_length=16)
    description=models.CharField(max_length=500, blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    is_deleted=models.BooleanField(default=False)
    deleted_at=models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table="devices"
        ordering=["-created_at","id"]
        constraints=[
            models.CheckConstraint(condition=Q(battery_percentage__gte=0)&Q(battery_percentage__lte=100),name="battery_0_100"),
            models.CheckConstraint(condition=Q(signal_strength__gte=-120)&Q(signal_strength__lte=0),name="signal_range"),
            models.CheckConstraint(condition=Q(temperature__gte=-80)&Q(temperature__lte=100),name="temperature_range"),
            models.CheckConstraint(condition=Q(humidity__gte=0)&Q(humidity__lte=100),name="humidity_range"),
            models.CheckConstraint(condition=Q(latitude__gte=-90)&Q(latitude__lte=90),name="latitude_range"),
            models.CheckConstraint(condition=Q(longitude__gte=-180)&Q(longitude__lte=180),name="longitude_range"),
            models.CheckConstraint(condition=Q(sampling_interval__gte=1)&Q(sampling_interval__lte=1440),name="sampling_interval_range"),
            models.CheckConstraint(condition=Q(upload_interval__gte=1)&Q(upload_interval__lte=1440),name="upload_interval_range"),
            models.CheckConstraint(condition=Q(upload_interval__gte=F("sampling_interval")),name="upload_gte_sampling"),
            models.CheckConstraint(condition=Q(power_source="EXTERNAL")|Q(is_charging=False),name="charging_requires_external"),
            models.CheckConstraint(condition=Q(manufactured_on__lte=F("registered_on")),name="manufactured_before_registered"),
            models.CheckConstraint(condition=(Q(is_deleted=False,deleted_at__isnull=True)|Q(is_deleted=True,deleted_at__isnull=False)),name="deleted_flag_timestamp"),
        ]
        indexes=[
            models.Index(fields=["device_status"],name="devices_status_idx"),
            models.Index(fields=["device_type"],name="devices_type_idx"),
            models.Index(fields=["last_reported_at"],name="devices_reported_idx"),
            models.Index(fields=["-created_at","id"],name="devices_created_idx"),
        ]
    def __str__(self):
        return f"{self.device_id} ({self.id})"
