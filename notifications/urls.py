from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    NotificationViewSet, UserNotificationViewSet, TodoItemViewSet,
    NotificationTemplateViewSet, MessageLogViewSet
)

router = DefaultRouter()
router.register(r'notifications', NotificationViewSet, basename='notification')
router.register(r'user-notifications', UserNotificationViewSet, basename='user-notification')
router.register(r'todos', TodoItemViewSet, basename='todo')
router.register(r'templates', NotificationTemplateViewSet, basename='template')
router.register(r'logs', MessageLogViewSet, basename='log')

urlpatterns = [
    path('', include(router.urls)),
]
