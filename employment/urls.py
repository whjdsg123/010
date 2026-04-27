from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    EmploymentRecordViewSet, DuplicateCheckLogViewSet, EmploymentVerificationViewSet,
    EmploymentArchiveViewSet, EmploymentStatisticsViewSet
)

router = DefaultRouter()
router.register(r'records', EmploymentRecordViewSet, basename='record')
router.register(r'duplicate-logs', DuplicateCheckLogViewSet, basename='duplicate-log')
router.register(r'verifications', EmploymentVerificationViewSet, basename='verification')
router.register(r'archives', EmploymentArchiveViewSet, basename='archive')
router.register(r'statistics', EmploymentStatisticsViewSet, basename='statistics')

urlpatterns = [
    path('', include(router.urls)),
]
