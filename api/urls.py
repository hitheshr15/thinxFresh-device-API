from django.urls import path
from .views import DevicesList, DeviceDetail
urlpatterns=[
    path("devices/",DevicesList.as_view(),name="devices-list"),
    path("devices/<uuid:pk>/",DeviceDetail.as_view(),name="device-detail"),
]
