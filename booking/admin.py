from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import (
    Room, TimeSlot, Booking, CheckInRecord, RoomMaintenance, BookingBlacklist
)


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'room_type', 'location', 'capacity', 'status', 'is_active', 'created_at')
    list_filter = ('room_type', 'status', 'is_active')
    search_fields = ('name', 'code', 'location', 'description')
    filter_horizontal = ('allowed_grades',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('name', 'code', 'room_type', 'location', 'capacity', 'image', 'qr_code')}),
        (_('描述信息'), {'fields': ('description', 'equipment')}),
        (_('预约规则'), {'fields': ('allowed_grades', 'min_booking_hours', 'max_booking_hours', 'advance_booking_days')}),
        (_('状态信息'), {'fields': ('status', 'is_active')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ('room', 'day_of_week', 'start_time', 'end_time', 'is_active', 'created_at')
    list_filter = ('day_of_week', 'is_active', 'room')
    search_fields = ('room__name', 'room__code')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('room', 'day_of_week', 'start_time', 'end_time')}),
        (_('状态信息'), {'fields': ('is_active',)}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'room', 'user', 'booking_date', 'start_time', 'end_time',
        'status', 'checked_in_at', 'checked_out_at', 'created_at'
    )
    list_filter = ('status', 'booking_date', 'room')
    search_fields = (
        'user__username', 'user__first_name', 'user__last_name',
        'room__name', 'room__code', 'purpose'
    )
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('room', 'user', 'student', 'teacher')}),
        (_('预约时间'), {'fields': ('booking_date', 'start_time', 'end_time', 'duration_hours')}),
        (_('预约详情'), {'fields': ('purpose', 'description', 'participants', 'contact_phone')}),
        (_('状态信息'), {'fields': ('status',)}),
        (_('签到签退'), {
            'fields': ('checked_in_at', 'checked_out_at', 'actual_duration_minutes', 'check_in_method')
        }),
        (_('审批信息'), {'fields': ('approved_by', 'approval_comment', 'approved_at')}),
        (_('取消信息'), {'fields': ('cancelled_by', 'cancel_reason', 'cancelled_at')}),
        (_('其他'), {'fields': ('remark', 'created_at', 'updated_at')}),
    )


@admin.register(CheckInRecord)
class CheckInRecordAdmin(admin.ModelAdmin):
    list_display = ('booking', 'check_type', 'check_time', 'check_method', 'operator', 'created_at')
    list_filter = ('check_type', 'check_method')
    search_fields = ('booking__room__name', 'booking__user__username')
    readonly_fields = ('created_at',)
    fieldsets = (
        (_('基本信息'), {'fields': ('booking', 'check_type', 'check_time', 'check_method')}),
        (_('详细信息'), {'fields': ('device_info', 'location_info', 'operator', 'remark')}),
        (_('时间信息'), {'fields': ('created_at',)}),
    )


@admin.register(RoomMaintenance)
class RoomMaintenanceAdmin(admin.ModelAdmin):
    list_display = ('room', 'maintenance_type', 'start_date', 'end_date', 'status', 'operator', 'created_at')
    list_filter = ('maintenance_type', 'status', 'room')
    search_fields = ('room__name', 'room__code', 'description')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('room', 'maintenance_type', 'operator')}),
        (_('时间信息'), {'fields': ('start_date', 'end_date')}),
        (_('状态信息'), {'fields': ('status', 'cost')}),
        (_('详细信息'), {'fields': ('description', 'remark')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(BookingBlacklist)
class BookingBlacklistAdmin(admin.ModelAdmin):
    list_display = ('user', 'start_date', 'end_date', 'is_active', 'operator', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'reason')
    readonly_fields = ('created_at',)
    fieldsets = (
        (_('基本信息'), {'fields': ('user', 'operator')}),
        (_('黑名单信息'), {'fields': ('reason', 'start_date', 'end_date', 'is_active')}),
        (_('其他'), {'fields': ('remark', 'created_at')}),
    )
