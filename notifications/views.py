from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import (
    Notification, UserNotification, TodoItem, NotificationTemplate, MessageLog
)
from .serializers import (
    NotificationSerializer, UserNotificationSerializer, TodoItemSerializer,
    NotificationTemplateSerializer, MessageLogSerializer
)
from users.models import User


class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.select_related('sender').all()
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)

    @action(detail=True, methods=['post'], url_path='send')
    def send_notification(self, request, pk=None):
        notification = self.get_object()
        user = request.user
        
        if not (user.is_superuser or user.is_admin or user.is_career_center):
            return Response({'detail': '无权限操作'}, status=status.HTTP_403_FORBIDDEN)
        
        if notification.status not in ['DRAFT', 'PENDING']:
            return Response({'detail': '当前状态无法发送'}, status=status.HTTP_400_BAD_REQUEST)
        
        notification.status = 'SENT'
        notification.actual_send_time = timezone.now()
        notification.save()
        
        if notification.is_global:
            users = User.objects.filter(is_active=True)
            for user_obj in users:
                UserNotification.objects.get_or_create(
                    notification=notification,
                    user=user_obj
                )
        
        serializer = self.get_serializer(notification)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='my-notifications')
    def my_notifications(self, request):
        user = request.user
        is_read = request.query_params.get('is_read')
        
        user_notifications = UserNotification.objects.select_related('notification').filter(
            user=user,
            is_deleted=False
        )
        
        if is_read is not None:
            user_notifications = user_notifications.filter(is_read=is_read == 'true')
        
        serializer = UserNotificationSerializer(user_notifications, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='unread-count')
    def unread_count(self, request):
        user = request.user
        count = UserNotification.objects.filter(
            user=user,
            is_read=False,
            is_deleted=False
        ).count()
        return Response({'unread_count': count})


class UserNotificationViewSet(viewsets.ModelViewSet):
    queryset = UserNotification.objects.select_related('notification', 'user').all()
    serializer_class = UserNotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        return queryset.filter(user=user, is_deleted=False)

    @action(detail=True, methods=['post'], url_path='mark-read')
    def mark_read(self, request, pk=None):
        user_notification = self.get_object()
        user_notification.is_read = True
        user_notification.read_at = timezone.now()
        user_notification.save()
        serializer = self.get_serializer(user_notification)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='mark-unread')
    def mark_unread(self, request, pk=None):
        user_notification = self.get_object()
        user_notification.is_read = False
        user_notification.read_at = None
        user_notification.save()
        serializer = self.get_serializer(user_notification)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='toggle-star')
    def toggle_star(self, request, pk=None):
        user_notification = self.get_object()
        user_notification.is_starred = not user_notification.is_starred
        user_notification.save()
        serializer = self.get_serializer(user_notification)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='delete')
    def soft_delete(self, request, pk=None):
        user_notification = self.get_object()
        user_notification.is_deleted = True
        user_notification.deleted_at = timezone.now()
        user_notification.save()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['post'], url_path='mark-all-read')
    def mark_all_read(self, request):
        user = request.user
        UserNotification.objects.filter(
            user=user,
            is_read=False,
            is_deleted=False
        ).update(is_read=True, read_at=timezone.now())
        return Response({'detail': '所有消息已标记为已读'})


class TodoItemViewSet(viewsets.ModelViewSet):
    queryset = TodoItem.objects.select_related(
        'user', 'created_by', 'assigned_by', 'parent_todo'
    ).all()
    serializer_class = TodoItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        
        return queryset.filter(user=user)

    def perform_create(self, serializer):
        user = self.request.user
        serializer.save(user=user, created_by=user)

    @action(detail=False, methods=['get'], url_path='my-todos')
    def my_todos(self, request):
        user = request.user
        status_filter = request.query_params.get('status')
        category = request.query_params.get('category')
        
        queryset = self.get_queryset().filter(user=user)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if category:
            queryset = queryset.filter(category=category)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='overdue')
    def overdue_todos(self, request):
        user = request.user
        now = timezone.now()
        
        queryset = self.get_queryset().filter(
            user=user,
            status__in=['PENDING', 'IN_PROGRESS'],
            due_date__lt=now
        )
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='upcoming')
    def upcoming_todos(self, request):
        user = request.user
        now = timezone.now()
        days = int(request.query_params.get('days', 7))
        
        end_date = now + timezone.timedelta(days=days)
        
        queryset = self.get_queryset().filter(
            user=user,
            status__in=['PENDING', 'IN_PROGRESS'],
            due_date__gte=now,
            due_date__lte=end_date
        )
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='complete')
    def complete_todo(self, request, pk=None):
        todo = self.get_object()
        user = request.user
        
        if todo.user != user and not (user.is_superuser or user.is_admin or user.is_career_center):
            return Response({'detail': '无权限操作'}, status=status.HTTP_403_FORBIDDEN)
        
        todo.status = 'COMPLETED'
        todo.completed_at = timezone.now()
        todo.completed_comment = request.data.get('comment', '')
        todo.save()
        
        serializer = self.get_serializer(todo)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel_todo(self, request, pk=None):
        todo = self.get_object()
        user = request.user
        
        if todo.user != user and not (user.is_superuser or user.is_admin or user.is_career_center):
            return Response({'detail': '无权限操作'}, status=status.HTTP_403_FORBIDDEN)
        
        todo.status = 'CANCELLED'
        todo.save()
        
        serializer = self.get_serializer(todo)
        return Response(serializer.data)


class NotificationTemplateViewSet(viewsets.ModelViewSet):
    queryset = NotificationTemplate.objects.all()
    serializer_class = NotificationTemplateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()


class MessageLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MessageLog.objects.select_related('user', 'notification').all()
    serializer_class = MessageLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        return [permissions.IsAdminUser()]
