from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import (
    Notification, UserNotification, TodoItem, NotificationTemplate, MessageLog
)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'notification_type', 'priority', 'sender', 'status',
        'scheduled_send_time', 'actual_send_time', 'is_global', 'created_at'
    )
    list_filter = ('notification_type', 'priority', 'status', 'is_global')
    search_fields = ('title', 'content')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('title', 'content', 'notification_type', 'priority', 'sender')}),
        (_('发送配置'), {'fields': ('channels', 'status', 'scheduled_send_time', 'actual_send_time', 'expire_time')}),
        (_('操作配置'), {'fields': ('action_url', 'action_text', 'related_model', 'related_id', 'extra_data')}),
        (_('其他'), {'fields': ('is_global', 'created_at', 'updated_at')}),
    )


@admin.register(UserNotification)
class UserNotificationAdmin(admin.ModelAdmin):
    list_display = (
        'notification', 'user', 'is_read', 'read_at', 'is_starred',
        'is_deleted', 'created_at'
    )
    list_filter = ('is_read', 'is_starred', 'is_deleted')
    search_fields = ('user__username', 'notification__title')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('notification', 'user')}),
        (_('状态信息'), {'fields': ('is_read', 'read_at', 'is_starred', 'is_deleted', 'deleted_at')}),
        (_('发送记录'), {'fields': ('channels_sent', 'channels_failed', 'email_sent_at', 'sms_sent_at', 'push_sent_at')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(TodoItem)
class TodoItemAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'user', 'category', 'status', 'priority', 'due_date',
        'reminder_time', 'created_at'
    )
    list_filter = ('category', 'status', 'priority', 'is_recurring')
    search_fields = ('title', 'description', 'user__username')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('user', 'title', 'description', 'category', 'parent_todo')}),
        (_('状态信息'), {'fields': ('status', 'priority', 'due_date')}),
        (_('提醒设置'), {'fields': ('reminder_time', 'reminder_sent', 'reminder_sent_at')}),
        (_('完成信息'), {'fields': ('completed_at', 'completed_comment')}),
        (_('关联信息'), {'fields': ('related_model', 'related_id', 'action_url', 'tags', 'extra_data')}),
        (_('创建分配'), {'fields': ('created_by', 'assigned_by')}),
        (_('重复设置'), {'fields': ('is_recurring', 'recurring_pattern')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'code', 'notification_type', 'default_priority', 'is_active', 'created_at'
    )
    list_filter = ('notification_type', 'default_priority', 'is_active')
    search_fields = ('name', 'code')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('name', 'code', 'notification_type', 'description')}),
        (_('配置信息'), {'fields': ('channels', 'default_priority', 'is_active', 'variables')}),
        (_('模板内容'), {'fields': ('subject', 'in_app_template', 'email_template', 'sms_template', 'push_template')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(MessageLog)
class MessageLogAdmin(admin.ModelAdmin):
    list_display = (
        'user', 'notification', 'message_type', 'recipient', 'status',
        'sent_at', 'provider', 'created_at'
    )
    list_filter = ('message_type', 'status', 'provider')
    search_fields = ('recipient', 'subject', 'user__username')
    readonly_fields = ('created_at',)
    fieldsets = (
        (_('基本信息'), {'fields': ('user', 'notification', 'message_type', 'recipient')}),
        (_('消息内容'), {'fields': ('subject', 'content')}),
        (_('状态信息'), {'fields': ('status', 'error_message', 'sent_at')}),
        (_('服务商信息'), {'fields': ('provider', 'provider_message_id', 'extra_data')}),
        (_('时间信息'), {'fields': ('created_at',)}),
    )
