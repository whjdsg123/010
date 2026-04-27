from rest_framework import serializers
from .models import (
    Notification, UserNotification, TodoItem, NotificationTemplate, MessageLog
)
from users.serializers import UserSerializer


class NotificationSerializer(serializers.ModelSerializer):
    sender = UserSerializer(read_only=True)
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Notification
        fields = [
            'id', 'title', 'content', 'notification_type', 'notification_type_display',
            'priority', 'priority_display', 'channels', 'sender', 'status', 'status_display',
            'scheduled_send_time', 'actual_send_time', 'expire_time', 'action_url',
            'action_text', 'related_model', 'related_id', 'extra_data', 'is_global',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['sender', 'status', 'actual_send_time', 'created_at', 'updated_at']


class UserNotificationSerializer(serializers.ModelSerializer):
    notification = NotificationSerializer(read_only=True)
    notification_id = serializers.IntegerField(write_only=True, required=False)
    user = UserSerializer(read_only=True)

    class Meta:
        model = UserNotification
        fields = [
            'id', 'notification', 'notification_id', 'user', 'is_read', 'read_at',
            'is_starred', 'is_deleted', 'deleted_at', 'channels_sent', 'channels_failed',
            'email_sent_at', 'sms_sent_at', 'push_sent_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'channels_sent', 'channels_failed', 'email_sent_at',
                            'sms_sent_at', 'push_sent_at', 'created_at', 'updated_at']


class TodoItemSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    created_by = UserSerializer(read_only=True)
    assigned_by = UserSerializer(read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)

    class Meta:
        model = TodoItem
        fields = [
            'id', 'user', 'title', 'description', 'category', 'category_display',
            'status', 'status_display', 'priority', 'priority_display', 'due_date',
            'reminder_time', 'reminder_sent', 'reminder_sent_at', 'completed_at',
            'completed_comment', 'related_model', 'related_id', 'action_url',
            'tags', 'extra_data', 'created_by', 'assigned_by', 'is_recurring',
            'recurring_pattern', 'parent_todo', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'user', 'created_by', 'assigned_by', 'reminder_sent', 'reminder_sent_at',
            'completed_at', 'created_at', 'updated_at'
        ]


class NotificationTemplateSerializer(serializers.ModelSerializer):
    notification_type_display = serializers.CharField(source='get_notification_type_display', read_only=True)
    default_priority_display = serializers.CharField(source='get_default_priority_display', read_only=True)

    class Meta:
        model = NotificationTemplate
        fields = [
            'id', 'name', 'code', 'notification_type', 'notification_type_display',
            'channels', 'subject', 'in_app_template', 'email_template', 'sms_template',
            'push_template', 'variables', 'default_priority', 'default_priority_display',
            'is_active', 'description', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class MessageLogSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    notification = NotificationSerializer(read_only=True)
    message_type_display = serializers.CharField(source='get_message_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = MessageLog
        fields = [
            'id', 'user', 'notification', 'message_type', 'message_type_display',
            'recipient', 'subject', 'content', 'status', 'status_display',
            'error_message', 'sent_at', 'provider', 'provider_message_id',
            'extra_data', 'created_at'
        ]
        read_only_fields = ['created_at']
