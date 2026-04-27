from rest_framework import serializers
from .models import (
    Room, TimeSlot, Booking, CheckInRecord, RoomMaintenance, BookingBlacklist
)
from users.serializers import GradeSerializer, UserSerializer, StudentProfileSerializer, TeacherProfileSerializer


class RoomSerializer(serializers.ModelSerializer):
    allowed_grades = GradeSerializer(many=True, read_only=True)
    allowed_grade_ids = serializers.ListField(child=serializers.IntegerField(), write_only=True, required=False)
    room_type_display = serializers.CharField(source='get_room_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Room
        fields = [
            'id', 'name', 'code', 'room_type', 'room_type_display', 'location', 'capacity',
            'description', 'equipment', 'status', 'status_display', 'image', 'allowed_grades',
            'allowed_grade_ids', 'min_booking_hours', 'max_booking_hours',
            'advance_booking_days', 'is_active', 'qr_code', 'created_at', 'updated_at'
        ]
        read_only_fields = ['qr_code', 'created_at', 'updated_at']


class TimeSlotSerializer(serializers.ModelSerializer):
    room = RoomSerializer(read_only=True)
    room_id = serializers.IntegerField(write_only=True)
    day_of_week_display = serializers.CharField(source='get_day_of_week_display', read_only=True)

    class Meta:
        model = TimeSlot
        fields = [
            'id', 'room', 'room_id', 'day_of_week', 'day_of_week_display',
            'start_time', 'end_time', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class BookingSerializer(serializers.ModelSerializer):
    room = RoomSerializer(read_only=True)
    room_id = serializers.IntegerField(write_only=True)
    user = UserSerializer(read_only=True)
    student = StudentProfileSerializer(read_only=True)
    teacher = TeacherProfileSerializer(read_only=True)
    approved_by = UserSerializer(read_only=True)
    cancelled_by = UserSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    check_in_method_display = serializers.CharField(source='get_check_in_method_display', read_only=True)

    class Meta:
        model = Booking
        fields = [
            'id', 'room', 'room_id', 'user', 'student', 'teacher', 'booking_date',
            'start_time', 'end_time', 'duration_hours', 'purpose', 'description',
            'participants', 'contact_phone', 'status', 'status_display', 'checked_in_at',
            'checked_out_at', 'actual_duration_minutes', 'check_in_method', 'check_in_method_display',
            'approved_by', 'approval_comment', 'approved_at', 'cancelled_by',
            'cancel_reason', 'cancelled_at', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'user', 'student', 'teacher', 'approved_by', 'cancelled_by',
            'checked_in_at', 'checked_out_at', 'actual_duration_minutes',
            'check_in_method', 'approval_comment', 'approved_at', 'cancel_reason',
            'cancelled_at', 'created_at', 'updated_at'
        ]


class CheckInRecordSerializer(serializers.ModelSerializer):
    booking = BookingSerializer(read_only=True)
    operator = UserSerializer(read_only=True)
    check_type_display = serializers.CharField(source='get_check_type_display', read_only=True)
    check_method_display = serializers.CharField(source='get_check_method_display', read_only=True)

    class Meta:
        model = CheckInRecord
        fields = [
            'id', 'booking', 'check_type', 'check_type_display', 'check_time',
            'check_method', 'check_method_display', 'device_info', 'location_info',
            'operator', 'remark', 'created_at'
        ]
        read_only_fields = ['created_at']


class RoomMaintenanceSerializer(serializers.ModelSerializer):
    room = RoomSerializer(read_only=True)
    room_id = serializers.IntegerField(write_only=True)
    operator = UserSerializer(read_only=True)
    maintenance_type_display = serializers.CharField(source='get_maintenance_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = RoomMaintenance
        fields = [
            'id', 'room', 'room_id', 'maintenance_type', 'maintenance_type_display',
            'start_date', 'end_date', 'description', 'status', 'status_display',
            'operator', 'cost', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['operator', 'created_at', 'updated_at']


class BookingBlacklistSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    operator = UserSerializer(read_only=True)

    class Meta:
        model = BookingBlacklist
        fields = [
            'id', 'user', 'reason', 'start_date', 'end_date', 'is_active',
            'operator', 'remark', 'created_at'
        ]
        read_only_fields = ['operator', 'created_at']
