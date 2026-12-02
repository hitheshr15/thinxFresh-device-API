from django.shortcuts import render

# Create your views here.
from datetime import timezone
from decimal import Decimal, InvalidOperation
from django.db import transaction, IntegrityError
from django.db.models import Q
from django.utils import timezone as dj_timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from .models import Device
from .serializers import DeviceSerializer, CLIENT_FIELDS, MUTABLE_FIELDS
from .filters import filter_devices
from drf_spectacular.utils import extend_schema, OpenApiParameter

def err(message="Validation failed",errors=None,code=400):
    return Response({"success":False,"message":message,"errors":errors or {}},status=code)
def detail_data(obj):
    return DeviceSerializer(obj).data
def conflict(e):
    msg=str(e).lower()
    fields={}
    if "device_id" in msg: fields={"device_id":["Already exists."]}
    elif "serial_number" in msg: fields={"serial_number":["Already exists."]}
    elif "imei" in msg: fields={"imei":["Already exists."]}
    elif "iccid" in msg: fields={"iccid":["Already exists."]}
    return err("Conflict",fields or {"detail":["Duplicate identifier."]},409)
def get_active(pk):
    try:return Device.objects.get(pk=pk,is_deleted=False)
    except Device.DoesNotExist:return None


@extend_schema(
    summary="List and filter devices",
    description="""
    Retrieve all active devices.

    Supports search, filtering, ordering and pagination.
    Multiple filters can be combined.
    """,
    parameters=[
        OpenApiParameter("search", str, description="Search device ID, name or serial number"),

        OpenApiParameter("device_type", str, enum=["TF6", "TF6S"]),
        OpenApiParameter("device_status", str, enum=["AVAILABLE", "IN_TRIP", "MAINTENANCE"]),
        OpenApiParameter("movement_status", str, enum=["MOVING", "IDLE"]),
        OpenApiParameter("location_type", str, enum=["GPS", "WIFI", "CELL"]),

        OpenApiParameter("is_online", bool, description="Filter online devices"),
        OpenApiParameter("is_charging", bool, description="Filter charging devices"),

        OpenApiParameter("battery_min", float, description="Minimum battery percentage"),
        OpenApiParameter("battery_max", float, description="Maximum battery percentage"),

        OpenApiParameter("temperature_min", float, description="Minimum temperature"),
        OpenApiParameter("temperature_max", float, description="Maximum temperature"),

        OpenApiParameter("reported_from", str, description="Start timestamp (ISO 8601 with timezone)"),
        OpenApiParameter("reported_to", str, description="End timestamp (ISO 8601 with timezone)"),

        OpenApiParameter(
            "ordering",
            str,
            enum=[
                "device_name",
                "-device_name",
                "battery_percentage",
                "-battery_percentage",
                "last_reported_at",
                "-last_reported_at",
                "created_at",
                "-created_at",
            ],
        ),

        OpenApiParameter("page", int, description="Page number (default 1)"),
        OpenApiParameter("page_size", int, description="Records per page (1–100, default 10)"),
    ],
)
class DevicesList(APIView):
    permission_classes=[AllowAny]
    allowed={"search","device_type","device_status","is_online","is_charging","movement_status","location_type",
    "battery_min","battery_max","temperature_min","temperature_max","reported_from","reported_to",
    "ordering","page","page_size"}
    def get(self, request):
        qs = Device.objects.filter(is_deleted=False)
        # Apply filtering and ordering
        try:
            qs = filter_devices(qs, request.query_params)

        except ValidationError as e:
            return err(errors=e.detail,code=400)

        # Pagination
        try:
            page = int(request.query_params.get("page", "1"))
            size = int(request.query_params.get("page_size", "10"))

        except (ValueError, TypeError):
            return err(
                errors={"pagination": ["page and page_size must be integers."]})

        if page < 1 or size < 1 or size > 100:
            return err(
                errors={"pagination": ["page >= 1 and page_size 1–100 required."]})
        count = qs.count()
        start = (page - 1) * size
        results = [detail_data(obj)for obj in qs[start:start + size]]

        return Response({
            "success": True,
            "count": count,
            "page": page,
            "page_size": size,
            "results": results
        })
    def post(self,request):
        s = DeviceSerializer(data=request.data)

        if not s.is_valid():
            duplicate_fields = {}

            for field in ("device_id", "serial_number", "imei", "iccid"):
                if field in s.errors:
                    messages = s.errors[field]

                    if any(
                        "unique" in str(msg).lower()
                        or "already exists" in str(msg).lower()
                        for msg in messages
                    ):
                        duplicate_fields[field] = ["Already exists."]

            if duplicate_fields:
                return err("Conflict", duplicate_fields, 409)

            return err(errors=s.errors)

        try:
            with transaction.atomic():
                obj = s.save()

        except IntegrityError as e:
            return conflict(e)

        response = Response(
            {
                "success": True,
                "data": detail_data(obj)
            },
            status=201
        )

        response["Location"] = request.build_absolute_uri(
            f"/api/v1/devices/{obj.pk}/"
        )

        return response

class DeviceDetail(APIView):
    permission_classes=[AllowAny]
    def get(self,request,pk):
        obj=get_active(pk)
        if not obj:return err("Not found",{"detail":["Device not found."]},404)
        return Response({"success":True,"data":detail_data(obj)})
    def put(self,request,pk):
        obj=get_active(pk)
        if not obj:return err("Not found",{"detail":["Device not found."]},404)
        missing=set(MUTABLE_FIELDS)-set(request.data.keys()) if isinstance(request.data,dict) else set(MUTABLE_FIELDS)
        if missing:return err(errors={f:["This field is required for PUT."] for f in sorted(missing)})
        s=DeviceSerializer(obj,data=request.data)
        if not s.is_valid():return err(errors=s.errors)
        try:
            with transaction.atomic():
                obj=Device.objects.select_for_update().get(pk=pk,is_deleted=False)
                s.instance=obj
                s.save()
        except Device.DoesNotExist:return err("Not found",{"detail":["Device not found."]},404)
        except IntegrityError as e:return conflict(e)
        return Response({"success":True,"data":detail_data(obj)})
    def patch(self,request,pk):
        obj=get_active(pk)
        if not obj:return err("Not found",{"detail":["Device not found."]},404)
        if not isinstance(request.data,dict) or not request.data:return err(errors={"detail":["PATCH body must be a non-empty object."]})
        s=DeviceSerializer(obj,data=request.data,partial=True)
        if not s.is_valid():return err(errors=s.errors)
        try:
            with transaction.atomic():
                obj=Device.objects.select_for_update().get(pk=pk,is_deleted=False)
                s.instance=obj
                s.save()
        except Device.DoesNotExist:return err("Not found",{"detail":["Device not found."]},404)
        except IntegrityError as e:return conflict(e)
        return Response({"success":True,"data":detail_data(obj)})
    def delete(self,request,pk):
        try:
            with transaction.atomic():
                obj=Device.objects.select_for_update().get(pk=pk,is_deleted=False)
                if obj.device_status=="IN_TRIP":return err("Conflict",{"device_status":["IN_TRIP devices cannot be deleted."]},409)
                now=dj_timezone.now()
                obj.is_deleted=True;obj.deleted_at=now;obj.updated_at=now
                obj.save(update_fields=["is_deleted","deleted_at","updated_at"])
        except Device.DoesNotExist:return err("Not found",{"detail":["Device not found."]},404)
        return Response(status=204)
