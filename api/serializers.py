import re
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from rest_framework import serializers
from .models import Device

CLIENT_FIELDS = [
"device_id","device_name","device_type","serial_number","imei","iccid","manufacturer",
"model_number","hardware_version","firmware_version","battery_percentage","signal_strength",
"temperature","humidity","latitude","longitude","location_type","power_source","is_charging",
"is_online","movement_status","device_status","sampling_interval","upload_interval",
"last_reported_at","manufactured_on","registered_on","contact_email","contact_phone","description"
]
MUTABLE_FIELDS=[f for f in CLIENT_FIELDS if f not in ("device_id","serial_number","imei")]
READ_ONLY_FIELDS=["id","created_at","updated_at","is_deleted","deleted_at"]

def strict_int(value):
    if type(value) is not int: raise serializers.ValidationError("Must be a JSON integer.")
    return value
def strict_bool(value):
    if type(value) is not bool: raise serializers.ValidationError("Must be JSON true or false.")
    return value
def strict_decimal(value, max_decimals):
    if type(value) not in (int,float) or isinstance(value,bool):
        raise serializers.ValidationError("Must be a JSON number.")
    try: d=Decimal(str(value))
    except InvalidOperation: raise serializers.ValidationError("Invalid decimal.")
    if not d.is_finite(): raise serializers.ValidationError("Must be finite.")
    if max_decimals is not None and max(0, -d.as_tuple().exponent) > max_decimals:
        raise serializers.ValidationError(f"Must have at most {max_decimals} decimal places.")
    return d
class StrictInteger(serializers.IntegerField):
    def to_internal_value(self,v): return super().to_internal_value(strict_int(v))
class StrictBoolean(serializers.BooleanField):
    def to_internal_value(self,v): return strict_bool(v)
class StrictDecimal(serializers.DecimalField):
    def to_internal_value(self,v):
        d=strict_decimal(v,self.decimal_places)
        return super().to_internal_value(d)
class StrictDateField(serializers.DateField):
    def to_internal_value(self,v):
        if not isinstance(v,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",v):
            raise serializers.ValidationError("Use YYYY-MM-DD.")
        return super().to_internal_value(v)
class StrictDateTimeField(serializers.DateTimeField):
    def to_internal_value(self,v):
        if not isinstance(v,str) or not re.search(r"(Z|[+-]\d{2}:\d{2})$",v):
            raise serializers.ValidationError("Timestamp must include timezone (ISO 8601).")
        return super().to_internal_value(v)

class DeviceSerializer(serializers.ModelSerializer):
    device_id=serializers.RegexField(r"^TF-[A-Z0-9]{6,20}$",max_length=30)
    device_name=serializers.CharField(min_length=3,max_length=100,trim_whitespace=True)
    device_type=serializers.ChoiceField(choices=["TF6","TF6S"])
    serial_number=serializers.RegexField(r"^[A-Z0-9]{8,30}$",max_length=30)
    imei=serializers.RegexField(r"^[0-9]{15}$",max_length=15)
    iccid=serializers.RegexField(r"^[0-9]{19,20}$",max_length=20)
    manufacturer=serializers.CharField(min_length=2,max_length=80,trim_whitespace=True)
    model_number=serializers.RegexField(r"^[A-Za-z0-9_-]{2,40}$",max_length=40)
    hardware_version=serializers.RegexField(r"^\d+\.\d+(?:\.\d+)?$",max_length=20)
    firmware_version=serializers.RegexField(r"^\d+\.\d+\.\d+$",max_length=20)
    battery_percentage=StrictInteger(min_value=0,max_value=100)
    signal_strength=StrictInteger(min_value=-120,max_value=0)
    temperature=StrictDecimal(max_digits=5,decimal_places=2,min_value=Decimal("-80"),max_value=Decimal("100"))
    humidity=StrictDecimal(max_digits=5,decimal_places=2,min_value=Decimal("0"),max_value=Decimal("100"))
    latitude=StrictDecimal(max_digits=9,decimal_places=6,min_value=Decimal("-90"),max_value=Decimal("90"))
    longitude=StrictDecimal(max_digits=9,decimal_places=6,min_value=Decimal("-180"),max_value=Decimal("180"))
    location_type=serializers.ChoiceField(choices=["GPS","WIFI","CELL"])
    power_source=serializers.ChoiceField(choices=["BATTERY","EXTERNAL"])
    is_charging=StrictBoolean()
    is_online=StrictBoolean()
    movement_status=serializers.ChoiceField(choices=["MOVING","IDLE"])
    device_status=serializers.ChoiceField(choices=["AVAILABLE","IN_TRIP","MAINTENANCE"])
    sampling_interval=StrictInteger(min_value=1,max_value=1440)
    upload_interval=StrictInteger(min_value=1,max_value=1440)
    last_reported_at=StrictDateTimeField()
    manufactured_on=StrictDateField()
    registered_on=StrictDateField()
    contact_email=serializers.EmailField(max_length=254)
    contact_phone=serializers.RegexField(r"^\+[1-9]\d{7,14}$",max_length=16)
    description=serializers.CharField(max_length=500,allow_blank=True,trim_whitespace=True)

    class Meta:
        model=Device
        fields=CLIENT_FIELDS+READ_ONLY_FIELDS
        read_only_fields=READ_ONLY_FIELDS

    def create(self, validated_data):
        return Device.objects.create(**validated_data)


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance:
            for field in ("device_id", "serial_number", "imei"):
                self.fields[field].required = False

    def to_internal_value(self,data):
        if not isinstance(data,dict): raise serializers.ValidationError({"non_field_errors":["Expected a JSON object."]})
        unknown=set(data)-set(CLIENT_FIELDS)-set(READ_ONLY_FIELDS)
        errors={}
        if unknown: errors["unknown_fields"]=[f"Unknown field(s): {', '.join(sorted(unknown))}."]
        for f in READ_ONLY_FIELDS:
            if f in data: errors[f]=["Read-only field cannot be supplied."]
        if self.instance:
            for f in ("device_id","serial_number","imei"):
                if f in data: errors[f]=["This field is immutable."]
        if errors: raise serializers.ValidationError(errors)
        # Explicit null is rejected by all client fields.
        return super().to_internal_value(data)

    def validate_imei(self,value):
        digits=[int(x) for x in value]
        total=0
        for i,d in enumerate(reversed(digits)):
            if i%2==1:
                d*=2
                if d>9:d-=9
            total+=d
        if total%10: raise serializers.ValidationError("IMEI checksum is invalid.")
        return value

    def validate(self, attrs):
            merged = {}
    
            if self.instance:
                merged = {
                    f: getattr(self.instance, f)
                    for f in CLIENT_FIELDS
                }
    
            merged.update(attrs)
    
            # Check duplicate device identifiers
            duplicate_errors = {}
    
            for field in ("device_id", "serial_number", "imei"):
                value = attrs.get(field)
    
                if value:
                    if Device.objects.filter(**{field: value}).exclude(
                        pk=self.instance.pk if self.instance else None
                    ).exists():
                        duplicate_errors[field] = [
                            f"A device with this {field} already exists."
                        ]
    
            if duplicate_errors:
                raise serializers.ValidationError(duplicate_errors)
    
    
            return attrs

    def validate(self,attrs):
        merged={}
        if self.instance:
            merged={f:getattr(self.instance,f) for f in CLIENT_FIELDS}
        merged.update(attrs)
        if "sampling_interval" in merged and "upload_interval" in merged:
            s,u=merged["sampling_interval"],merged["upload_interval"]
            if u<s or u%s!=0:
                raise serializers.ValidationError({"upload_interval":["Must be >= sampling_interval and an exact multiple."]})
        if merged.get("is_charging") and merged.get("power_source")!="EXTERNAL":
            raise serializers.ValidationError({"is_charging":["Charging is allowed only when power_source is EXTERNAL."]})
        today=date.today()
        for f in ("manufactured_on","registered_on"):
            if f in merged and merged[f]>today: raise serializers.ValidationError({f:["Date cannot be in the future."]})
        if merged.get("manufactured_on") and merged.get("registered_on") and merged["manufactured_on"]>merged["registered_on"]:
            raise serializers.ValidationError({"manufactured_on":["Must be on or before registered_on."]})
        reported=merged.get("last_reported_at")
        if reported:
            reported_utc=reported.astimezone(timezone.utc)
            if reported_utc.date()>today: raise serializers.ValidationError({"last_reported_at":["Timestamp cannot be in the future."]})
            if merged.get("registered_on") and merged["registered_on"]>reported_utc.date():
                raise serializers.ValidationError({"registered_on":["Must be on or before UTC date of last_reported_at."]})
        if not self.instance and merged.get("device_status")=="IN_TRIP":
            raise serializers.ValidationError({"device_status":["POST may create only AVAILABLE or MAINTENANCE devices."]})
        return attrs

    
    