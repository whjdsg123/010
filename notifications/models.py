from django.db import models
from django.utils.translation import gettext_lazy as _
from users.models import User


class NotificationType(models.TextChoices):
    SYSTEM = 'SYSTEM', _('系统通知')
    INTERNSHIP = 'INTERNSHIP', _('实习通知')
    EMPLOYMENT = 'EMPLOYMENT', _('就业通知')
    BOOKING = 'BOOKING', _('预约通知')
    BUDGET = 'BUDGET', _('补贴通知')
    TODOLIST = 'TODOLIST', _('待办提醒')
    JOB_FAIR = 'JOB_FAIR', _('招聘会通知')
    AGREEMENT = 'AGREEMENT', _('协议通知')
    REPORT = 'REPORT', _('报告提醒')
    OTHER = 'OTHER', _('其他通知')


class NotificationPriority(models.TextChoices):
    HIGH = 'HIGH', _('高优先级')
    MEDIUM = 'MEDIUM', _('中优先级')
    LOW = 'LOW', _('低优先级')


class NotificationChannel(models.TextChoices):
    IN_APP = 'IN_APP', _('站内信')
    EMAIL = 'EMAIL', _('邮件')
    SMS = 'SMS', _('短信')
    PUSH = 'PUSH', _('推送')


class NotificationStatus(models.TextChoices):
    DRAFT = 'DRAFT', _('草稿')
    PENDING = 'PENDING', _('待发送')
    SENT = 'SENT', _('已发送')
    FAILED = 'FAILED', _('发送失败')
    CANCELLED = 'CANCELLED', _('已取消')


class Notification(models.Model):
    title = models.CharField(_('通知标题'), max_length=200)
    content = models.TextField(_('通知内容'))
    notification_type = models.CharField(
        _('通知类型'),
        max_length=20,
        choices=NotificationType.choices,
        default=NotificationType.SYSTEM
    )
    priority = models.CharField(
        _('优先级'),
        max_length=10,
        choices=NotificationPriority.choices,
        default=NotificationPriority.MEDIUM
    )
    channels = models.JSONField(
        _('发送渠道'),
        default=list,
        help_text=_('支持的渠道: IN_APP, EMAIL, SMS, PUSH')
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications',
        verbose_name=_('发送人')
    )
    status = models.CharField(
        _('发送状态'),
        max_length=20,
        choices=NotificationStatus.choices,
        default=NotificationStatus.DRAFT
    )
    scheduled_send_time = models.DateTimeField(_('定时发送时间'), blank=True, null=True)
    actual_send_time = models.DateTimeField(_('实际发送时间'), blank=True, null=True)
    expire_time = models.DateTimeField(_('过期时间'), blank=True, null=True)
    action_url = models.URLField(_('跳转链接'), max_length=500, blank=True, null=True)
    action_text = models.CharField(_('操作按钮文字'), max_length=50, blank=True, null=True)
    related_model = models.CharField(_('关联模型'), max_length=50, blank=True, null=True)
    related_id = models.IntegerField(_('关联ID'), blank=True, null=True)
    extra_data = models.JSONField(_('额外数据'), default=dict, blank=True)
    is_global = models.BooleanField(_('是否全局通知'), default=False)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('通知')
        verbose_name_plural = _('通知')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['notification_type', 'status']),
            models.Index(fields=['scheduled_send_time']),
        ]

    def __str__(self):
        return self.title


class UserNotification(models.Model):
    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name='user_notifications',
        verbose_name=_('通知')
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name=_('接收人')
    )
    is_read = models.BooleanField(_('是否已读'), default=False)
    read_at = models.DateTimeField(_('阅读时间'), blank=True, null=True)
    is_starred = models.BooleanField(_('是否星标'), default=False)
    is_deleted = models.BooleanField(_('是否删除'), default=False)
    deleted_at = models.DateTimeField(_('删除时间'), blank=True, null=True)
    channels_sent = models.JSONField(_('已发送渠道'), default=list, blank=True)
    channels_failed = models.JSONField(_('发送失败渠道'), default=list, blank=True)
    email_sent_at = models.DateTimeField(_('邮件发送时间'), blank=True, null=True)
    sms_sent_at = models.DateTimeField(_('短信发送时间'), blank=True, null=True)
    push_sent_at = models.DateTimeField(_('推送发送时间'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('用户通知')
        verbose_name_plural = _('用户通知')
        unique_together = ['notification', 'user']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read', 'is_deleted']),
            models.Index(fields=['notification', 'user']),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.notification.title}'


class TodoItem(models.Model):
    TODO_STATUS = [
        ('PENDING', _('待处理')),
        ('IN_PROGRESS', _('处理中')),
        ('COMPLETED', _('已完成')),
        ('CANCELLED', _('已取消')),
    ]

    TODO_CATEGORY = [
        ('WEEKLY_REPORT', _('实习周报')),
        ('MONTHLY_REPORT', _('实习月报')),
        ('MIDTERM_REPORT', _('中期报告')),
        ('FINAL_REPORT', _('最终报告')),
        ('AGREEMENT_SIGN', _('协议签署')),
        ('INTERVIEW', _('面试安排')),
        ('REVIEW', _('审核任务')),
        ('PAYMENT', _('补贴发放')),
        ('OTHER', _('其他任务')),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='todo_items',
        verbose_name=_('所属用户')
    )
    title = models.CharField(_('待办标题'), max_length=200)
    description = models.TextField(_('待办描述'), blank=True, null=True)
    category = models.CharField(
        _('分类'),
        max_length=20,
        choices=TODO_CATEGORY,
        default='OTHER'
    )
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=TODO_STATUS,
        default='PENDING'
    )
    priority = models.CharField(
        _('优先级'),
        max_length=10,
        choices=NotificationPriority.choices,
        default=NotificationPriority.MEDIUM
    )
    due_date = models.DateTimeField(_('截止时间'), blank=True, null=True)
    reminder_time = models.DateTimeField(_('提醒时间'), blank=True, null=True)
    reminder_sent = models.BooleanField(_('提醒已发送'), default=False)
    reminder_sent_at = models.DateTimeField(_('提醒发送时间'), blank=True, null=True)
    completed_at = models.DateTimeField(_('完成时间'), blank=True, null=True)
    completed_comment = models.TextField(_('完成备注'), blank=True, null=True)
    related_model = models.CharField(_('关联模型'), max_length=50, blank=True, null=True)
    related_id = models.IntegerField(_('关联ID'), blank=True, null=True)
    action_url = models.URLField(_('跳转链接'), max_length=500, blank=True, null=True)
    tags = models.JSONField(_('标签'), default=list, blank=True)
    extra_data = models.JSONField(_('额外数据'), default=dict, blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_todos',
        verbose_name=_('创建人')
    )
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_todos',
        verbose_name=_('分配人')
    )
    is_recurring = models.BooleanField(_('是否重复'), default=False)
    recurring_pattern = models.JSONField(_('重复规则'), default=dict, blank=True)
    parent_todo = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sub_todos',
        verbose_name=_('父待办')
    )
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('待办事项')
        verbose_name_plural = _('待办事项')
        ordering = ['-priority', 'due_date', '-created_at']
        indexes = [
            models.Index(fields=['user', 'status', 'due_date']),
            models.Index(fields=['category', 'status']),
            models.Index(fields=['due_date']),
        ]

    def __str__(self):
        return self.title


class NotificationTemplate(models.Model):
    name = models.CharField(_('模板名称'), max_length=100, unique=True)
    code = models.CharField(_('模板代码'), max_length=50, unique=True)
    notification_type = models.CharField(
        _('通知类型'),
        max_length=20,
        choices=NotificationType.choices,
        default=NotificationType.SYSTEM
    )
    channels = models.JSONField(
        _('支持渠道'),
        default=list,
        help_text=_('IN_APP, EMAIL, SMS, PUSH')
    )
    subject = models.CharField(_('邮件主题'), max_length=200, blank=True, null=True)
    in_app_template = models.TextField(_('站内信模板'), blank=True, null=True)
    email_template = models.TextField(_('邮件模板'), blank=True, null=True)
    sms_template = models.CharField(_('短信模板'), max_length=500, blank=True, null=True)
    push_template = models.CharField(_('推送模板'), max_length=200, blank=True, null=True)
    variables = models.JSONField(
        _('模板变量'),
        default=list,
        help_text=_('支持的变量列表，如 ["user_name", "date"]')
    )
    default_priority = models.CharField(
        _('默认优先级'),
        max_length=10,
        choices=NotificationPriority.choices,
        default=NotificationPriority.MEDIUM
    )
    is_active = models.BooleanField(_('是否启用'), default=True)
    description = models.TextField(_('模板描述'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('通知模板')
        verbose_name_plural = _('通知模板')
        ordering = ['code']

    def __str__(self):
        return f'{self.name} ({self.code})'


class MessageLog(models.Model):
    MESSAGE_TYPE = [
        ('IN_APP', _('站内信')),
        ('EMAIL', _('邮件')),
        ('SMS', _('短信')),
        ('PUSH', _('推送')),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='message_logs',
        verbose_name=_('接收用户')
    )
    notification = models.ForeignKey(
        Notification,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='message_logs',
        verbose_name=_('关联通知')
    )
    message_type = models.CharField(_('消息类型'), max_length=10, choices=MESSAGE_TYPE)
    recipient = models.CharField(_('接收者'), max_length=200)
    subject = models.CharField(_('主题'), max_length=500, blank=True, null=True)
    content = models.TextField(_('内容'), blank=True, null=True)
    status = models.CharField(
        _('发送状态'),
        max_length=20,
        choices=[
            ('SUCCESS', _('成功')),
            ('FAILED', _('失败')),
            ('PENDING', _('处理中')),
        ],
        default='PENDING'
    )
    error_message = models.TextField(_('错误信息'), blank=True, null=True)
    sent_at = models.DateTimeField(_('发送时间'), blank=True, null=True)
    provider = models.CharField(_('服务商'), max_length=50, blank=True, null=True)
    provider_message_id = models.CharField(_('服务商消息ID'), max_length=200, blank=True, null=True)
    extra_data = models.JSONField(_('额外数据'), default=dict, blank=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('消息发送日志')
        verbose_name_plural = _('消息发送日志')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['message_type', 'status']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f'{self.get_message_type_display()} - {self.recipient} ({self.get_status_display()})'
