from django.contrib import admin
from .models import Device
@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display=("device_id","device_name","device_type","device_status","battery_percentage","is_deleted")
    search_fields=("device_id","device_name","serial_number")
    list_filter=("device_type","device_status","is_deleted","is_online")
