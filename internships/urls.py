from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    InternshipPositionViewSet, InternshipApplicationViewSet, InternshipAgreementViewSet,
    InternshipProgressViewSet, InternshipReportViewSet, DailyAttendanceViewSet
)

router = DefaultRouter()
router.register(r'positions', InternshipPositionViewSet, basename='position')
router.register(r'applications', InternshipApplicationViewSet, basename='application')
router.register(r'agreements', InternshipAgreementViewSet, basename='agreement')
router.register(r'progress', InternshipProgressViewSet, basename='progress')
router.register(r'reports', InternshipReportViewSet, basename='report')
router.register(r'attendance', DailyAttendanceViewSet, basename='attendance')

urlpatterns = [
    path('', include(router.urls)),
]
