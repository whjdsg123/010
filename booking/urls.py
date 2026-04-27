from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RoomViewSet, TimeSlotViewSet, BookingViewSet, CheckInRecordViewSet,
    RoomMaintenanceViewSet, BookingBlacklistViewSet
)

router = DefaultRouter()
router.register(r'rooms', RoomViewSet, basename='room')
router.register(r'time-slots', TimeSlotViewSet, basename='time-slot')
router.register(r'bookings', BookingViewSet, basename='booking')
router.register(r'check-in-records', CheckInRecordViewSet, basename='check-in-record')
router.register(r'maintenances', RoomMaintenanceViewSet, basename='maintenance')
router.register(r'blacklists', BookingBlacklistViewSet, basename='blacklist')

urlpatterns = [
    path('', include(router.urls)),
]
