from django.db import models
from django.utils.translation import gettext_lazy as _
from users.models import User, Grade, TeacherProfile, StudentProfile


class RoomType(models.TextChoices):
    INTERVIEW_ROOM = 'INTERVIEW', _('面试间')
    CONSULTING_ROOM = 'CONSULTING', _('职业咨询室')
    MEETING_ROOM = 'MEETING', _('会议室')


class RoomStatus(models.TextChoices):
    AVAILABLE = 'AVAILABLE', _('可用')
    MAINTENANCE = 'MAINTENANCE', _('维护中')
    UNAVAILABLE = 'UNAVAILABLE', _('不可用')


class BookingStatus(models.TextChoices):
    PENDING = 'PENDING', _('待确认')
    CONFIRMED = 'CONFIRMED', _('已确认')
    CHECKED_IN = 'CHECKED_IN', _('已签到')
    COMPLETED = 'COMPLETED', _('已完成')
    CANCELLED = 'CANCELLED', _('已取消')
    NO_SHOW = 'NO_SHOW', _('未使用')


class Room(models.Model):
    name = models.CharField(_('房间名称'), max_length=100)
    code = models.CharField(_('房间编号'), max_length=20, unique=True)
    room_type = models.CharField(_('房间类型'), max_length=20, choices=RoomType.choices)
    location = models.CharField(_('位置'), max_length=200, blank=True, null=True)
    capacity = models.IntegerField(_('容纳人数'), default=1)
    description = models.TextField(_('房间描述'), blank=True, null=True)
    equipment = models.TextField(_('设备配置'), blank=True, null=True)
    status = models.CharField(_('状态'), max_length=20, choices=RoomStatus.choices, default=RoomStatus.AVAILABLE)
    image = models.ImageField(_('房间图片'), upload_to='rooms/', blank=True, null=True)
    allowed_grades = models.ManyToManyField(Grade, related_name='allowed_rooms', verbose_name=_('可预约年级'), blank=True)
    min_booking_hours = models.DecimalField(_('最小预约时长(小时)'), max_digits=3, decimal_places=1, default=0.5)
    max_booking_hours = models.DecimalField(_('最大预约时长(小时)'), max_digits=4, decimal_places=1, default=4.0)
    advance_booking_days = models.IntegerField(_('提前预约天数'), default=7)
    is_active = models.BooleanField(_('是否启用'), default=True)
    qr_code = models.ImageField(_('签到二维码'), upload_to='qrcodes/', blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('房间')
        verbose_name_plural = _('房间')
        ordering = ['code']

    def __str__(self):
        return f'{self.name} ({self.get_room_type_display()})'

    def save(self, *args, **kwargs):
        if not self.qr_code:
            self._generate_qr_code()
        super().save(*args, **kwargs)

    def _generate_qr_code(self):
        try:
            import qrcode
            from io import BytesIO
            from django.core.files.base import ContentFile
            
            qr_data = f'room:{self.code}:{self.id}'
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(qr_data)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            filename = f'qrcode_room_{self.code}.png'
            self.qr_code.save(filename, ContentFile(buffer.getvalue()), save=False)
        except ImportError:
            pass


class TimeSlot(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='time_slots', verbose_name=_('房间'))
    day_of_week = models.IntegerField(
        _('星期'),
        choices=[
            (1, _('周一')),
            (2, _('周二')),
            (3, _('周三')),
            (4, _('周四')),
            (5, _('周五')),
            (6, _('周六')),
            (7, _('周日')),
        ]
    )
    start_time = models.TimeField(_('开始时间'))
    end_time = models.TimeField(_('结束时间'))
    is_active = models.BooleanField(_('是否启用'), default=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('时间段')
        verbose_name_plural = _('时间段')
        ordering = ['day_of_week', 'start_time']
        unique_together = ['room', 'day_of_week', 'start_time', 'end_time']

    def __str__(self):
        return f'{self.room.name} - {self.get_day_of_week_display()} {self.start_time}-{self.end_time}'


class Booking(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='bookings', verbose_name=_('房间'))
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings', verbose_name=_('预约人'))
    student = models.ForeignKey(StudentProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='bookings', verbose_name=_('学生'))
    teacher = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='bookings', verbose_name=_('教师'))
    booking_date = models.DateField(_('预约日期'))
    start_time = models.TimeField(_('开始时间'))
    end_time = models.TimeField(_('结束时间'))
    duration_hours = models.DecimalField(_('时长(小时)'), max_digits=4, decimal_places=1, default=1.0)
    purpose = models.CharField(_('预约用途'), max_length=200)
    description = models.TextField(_('详细说明'), blank=True, null=True)
    participants = models.IntegerField(_('参与人数'), default=1)
    contact_phone = models.CharField(_('联系电话'), max_length=20, blank=True, null=True)
    status = models.CharField(_('预约状态'), max_length=20, choices=BookingStatus.choices, default=BookingStatus.PENDING)
    checked_in_at = models.DateTimeField(_('签到时间'), blank=True, null=True)
    checked_out_at = models.DateTimeField(_('签退时间'), blank=True, null=True)
    actual_duration_minutes = models.IntegerField(_('实际使用时长(分钟)'), blank=True, null=True)
    check_in_method = models.CharField(
        _('签到方式'),
        max_length=20,
        choices=[
            ('QR_CODE', _('扫码签到')),
            ('MANUAL', _('手动签到')),
            ('SYSTEM', _('系统自动')),
        ],
        blank=True, null=True
    )
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_bookings', verbose_name=_('审批人'))
    approval_comment = models.TextField(_('审批意见'), blank=True, null=True)
    approved_at = models.DateTimeField(_('审批时间'), blank=True, null=True)
    cancelled_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='cancelled_bookings', verbose_name=_('取消人'))
    cancel_reason = models.TextField(_('取消原因'), blank=True, null=True)
    cancelled_at = models.DateTimeField(_('取消时间'), blank=True, null=True)
    remark = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('预约记录')
        verbose_name_plural = _('预约记录')
        ordering = ['-booking_date', '-start_time']
        indexes = [
            models.Index(fields=['room', 'booking_date', 'status']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['booking_date', 'start_time']),
        ]

    def __str__(self):
        return f'{self.room.name} - {self.booking_date} {self.start_time}-{self.end_time}'

    def save(self, *args, **kwargs):
        if self.checked_in_at and self.checked_out_at:
            delta = self.checked_out_at - self.checked_in_at
            self.actual_duration_minutes = int(delta.total_seconds() / 60)
        super().save(*args, **kwargs)


class CheckInRecord(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='check_in_records', verbose_name=_('预约记录'))
    check_type = models.CharField(
        _('记录类型'),
        max_length=10,
        choices=[
            ('IN', _('签到')),
            ('OUT', _('签退')),
        ]
    )
    check_time = models.DateTimeField(_('时间'))
    check_method = models.CharField(
        _('方式'),
        max_length=20,
        choices=[
            ('QR_CODE', _('扫码')),
            ('MANUAL', _('手动')),
            ('SYSTEM', _('系统自动')),
        ]
    )
    device_info = models.TextField(_('设备信息'), blank=True, null=True)
    location_info = models.TextField(_('位置信息'), blank=True, null=True)
    operator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='check_operations', verbose_name=_('操作人'))
    remark = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('签到记录')
        verbose_name_plural = _('签到记录')
        ordering = ['-check_time']

    def __str__(self):
        return f'{self.booking} - {self.get_check_type_display()} @ {self.check_time}'


class RoomMaintenance(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='maintenances', verbose_name=_('房间'))
    maintenance_type = models.CharField(
        _('维护类型'),
        max_length=20,
        choices=[
            ('DAILY', _('日常维护')),
            ('REPAIR', _('维修')),
            ('CLEANING', _('清洁')),
            ('INSPECTION', _('检查')),
            ('OTHER', _('其他')),
        ]
    )
    start_date = models.DateField(_('开始日期'))
    end_date = models.DateField(_('结束日期'))
    description = models.TextField(_('维护说明'))
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=[
            ('SCHEDULED', _('已排期')),
            ('IN_PROGRESS', _('进行中')),
            ('COMPLETED', _('已完成')),
            ('CANCELLED', _('已取消')),
        ],
        default='SCHEDULED'
    )
    operator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='maintenance_operations', verbose_name=_('操作人'))
    cost = models.DecimalField(_('费用'), max_digits=10, decimal_places=2, blank=True, null=True)
    remark = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('房间维护')
        verbose_name_plural = _('房间维护')
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.room.name} - {self.get_maintenance_type_display()} ({self.start_date})'


class BookingBlacklist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blacklist_records', verbose_name=_('用户'))
    reason = models.TextField(_('原因'))
    start_date = models.DateField(_('开始日期'))
    end_date = models.DateField(_('结束日期'))
    is_active = models.BooleanField(_('是否有效'), default=True)
    operator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='blacklist_operations', verbose_name=_('操作人'))
    remark = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('预约黑名单')
        verbose_name_plural = _('预约黑名单')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - 黑名单记录'
