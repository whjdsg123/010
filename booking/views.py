from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
from .models import (
    Room, TimeSlot, Booking, CheckInRecord, RoomMaintenance, BookingBlacklist
)
from .serializers import (
    RoomSerializer, TimeSlotSerializer, BookingSerializer, CheckInRecordSerializer,
    RoomMaintenanceSerializer, BookingBlacklistSerializer
)
from users.models import StudentProfile, TeacherProfile


class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.prefetch_related('allowed_grades').all()
    serializer_class = RoomSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()

    @action(detail=False, methods=['get'], url_path='available')
    def available_rooms(self, request):
        room_type = request.query_params.get('room_type')
        booking_date = request.query_params.get('booking_date')
        start_time = request.query_params.get('start_time')
        end_time = request.query_params.get('end_time')
        
        queryset = self.get_queryset().filter(is_active=True, status='AVAILABLE')
        
        if room_type:
            queryset = queryset.filter(room_type=room_type)
        
        user = request.user
        if user.is_student:
            try:
                student = user.student_profile
                if student.grade:
                    queryset = queryset.filter(allowed_grades=student.grade)
            except StudentProfile.DoesNotExist:
                pass
        
        if booking_date and start_time and end_time:
            try:
                booking_date = datetime.strptime(booking_date, '%Y-%m-%d').date()
                start_time = datetime.strptime(start_time, '%H:%M').time()
                end_time = datetime.strptime(end_time, '%H:%M').time()
                
                overlapping_bookings = Booking.objects.filter(
                    booking_date=booking_date,
                    status__in=['PENDING', 'CONFIRMED', 'CHECKED_IN'],
                    start_time__lt=end_time,
                    end_time__gt=start_time
                ).values_list('room_id', flat=True)
                
                queryset = queryset.exclude(id__in=overlapping_bookings)
            except (ValueError, TypeError):
                pass
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='availability')
    def room_availability(self, request, pk=None):
        room = self.get_object()
        date = request.query_params.get('date', timezone.now().strftime('%Y-%m-%d'))
        
        try:
            date = datetime.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            date = timezone.now().date()
        
        bookings = Booking.objects.filter(
            room=room,
            booking_date=date,
            status__in=['PENDING', 'CONFIRMED', 'CHECKED_IN']
        ).order_by('start_time')
        
        time_slots = TimeSlot.objects.filter(room=room, is_active=True)
        
        booked_slots = []
        for booking in bookings:
            booked_slots.append({
                'start_time': booking.start_time.strftime('%H:%M'),
                'end_time': booking.end_time.strftime('%H:%M'),
                'status': booking.status,
                'purpose': booking.purpose
            })
        
        return Response({
            'room': RoomSerializer(room).data,
            'date': date.strftime('%Y-%m-%d'),
            'time_slots': TimeSlotSerializer(time_slots, many=True).data,
            'booked_slots': booked_slots
        })


class TimeSlotViewSet(viewsets.ModelViewSet):
    queryset = TimeSlot.objects.select_related('room').all()
    serializer_class = TimeSlotSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.select_related(
        'room', 'user', 'student', 'teacher', 'approved_by', 'cancelled_by'
    ).all()
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        elif user.is_student or user.is_teacher:
            return queryset.filter(user=user)
        
        return queryset.none()

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        user = request.user
        room_id = request.data.get('room_id')
        booking_date = request.data.get('booking_date')
        start_time = request.data.get('start_time')
        end_time = request.data.get('end_time')
        
        try:
            booking_date = datetime.strptime(booking_date, '%Y-%m-%d').date()
            start_time = datetime.strptime(start_time, '%H:%M').time()
            end_time = datetime.strptime(end_time, '%H:%M').time()
        except (ValueError, TypeError):
            return Response({'detail': '无效的时间格式'}, status=status.HTTP_400_BAD_REQUEST)
        
        if BookingBlacklist.objects.filter(
            user=user, is_active=True,
            start_date__lte=booking_date,
            end_date__gte=booking_date
        ).exists():
            return Response({'detail': '您在黑名单中，无法预约'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            room = Room.objects.get(id=room_id)
        except Room.DoesNotExist:
            return Response({'detail': '房间不存在'}, status=status.HTTP_404_NOT_FOUND)
        
        if not room.is_active or room.status != 'AVAILABLE':
            return Response({'detail': '房间不可用'}, status=status.HTTP_400_BAD_REQUEST)
        
        if user.is_student:
            try:
                student = user.student_profile
                if student.grade and room.allowed_grades.exists() and student.grade not in room.allowed_grades.all():
                    return Response({'detail': '您的年级无权限预约此房间'}, status=status.HTTP_403_FORBIDDEN)
            except StudentProfile.DoesNotExist:
                pass
        
        start_datetime = datetime.combine(booking_date, start_time)
        if start_datetime < timezone.now():
            return Response({'detail': '预约时间不能早于当前时间'}, status=status.HTTP_400_BAD_REQUEST)
        
        max_advance_date = timezone.now().date() + timedelta(days=room.advance_booking_days)
        if booking_date > max_advance_date:
            return Response(
                {'detail': f'最多只能提前{room.advance_booking_days}天预约'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        start_delta = timedelta(hours=start_time.hour, minutes=start_time.minute)
        end_delta = timedelta(hours=end_time.hour, minutes=end_time.minute)
        duration_hours = (end_delta - start_delta).total_seconds() / 3600
        
        if duration_hours < room.min_booking_hours:
            return Response(
                {'detail': f'最少预约时长为{room.min_booking_hours}小时'},
                status=status.HTTP_400_BAD_REQUEST
            )
        if duration_hours > room.max_booking_hours:
            return Response(
                {'detail': f'最多预约时长为{room.max_booking_hours}小时'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        overlapping_bookings = Booking.objects.filter(
            room=room,
            booking_date=booking_date,
            status__in=['PENDING', 'CONFIRMED', 'CHECKED_IN'],
            start_time__lt=end_time,
            end_time__gt=start_time
        )
        
        if overlapping_bookings.exists():
            return Response({'detail': '该时间段已被预约'}, status=status.HTTP_400_BAD_REQUEST)
        
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        user = self.request.user
        student = None
        teacher = None
        
        if user.is_student:
            try:
                student = user.student_profile
            except StudentProfile.DoesNotExist:
                pass
        elif user.is_teacher:
            try:
                teacher = user.teacher_profile
            except TeacherProfile.DoesNotExist:
                pass
        
        serializer.save(user=user, student=student, teacher=teacher, status='PENDING')

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel_booking(self, request, pk=None):
        booking = self.get_object()
        user = request.user
        
        if booking.user != user and not (user.is_superuser or user.is_admin or user.is_career_center):
            return Response({'detail': '无权限取消此预约'}, status=status.HTTP_403_FORBIDDEN)
        
        if booking.status in ['CANCELLED', 'COMPLETED', 'NO_SHOW']:
            return Response({'detail': '当前状态无法取消'}, status=status.HTTP_400_BAD_REQUEST)
        
        booking.status = 'CANCELLED'
        booking.cancelled_by = user
        booking.cancel_reason = request.data.get('reason', '用户取消')
        booking.cancelled_at = timezone.now()
        booking.save()
        
        serializer = self.get_serializer(booking)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='approve')
    def approve_booking(self, request, pk=None):
        booking = self.get_object()
        user = request.user
        
        if not (user.is_superuser or user.is_admin or user.is_career_center):
            return Response({'detail': '无权限审批'}, status=status.HTTP_403_FORBIDDEN)
        
        if booking.status != 'PENDING':
            return Response({'detail': '仅待确认状态可审批'}, status=status.HTTP_400_BAD_REQUEST)
        
        booking.status = 'CONFIRMED'
        booking.approved_by = user
        booking.approval_comment = request.data.get('comment', '')
        booking.approved_at = timezone.now()
        booking.save()
        
        serializer = self.get_serializer(booking)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='check-in')
    def check_in(self, request, pk=None):
        booking = self.get_object()
        user = request.user
        
        if booking.status not in ['CONFIRMED', 'CHECKED_IN']:
            return Response({'detail': '仅已确认状态可签到'}, status=status.HTTP_400_BAD_REQUEST)
        
        if booking.checked_in_at:
            return Response({'detail': '已签到，请勿重复操作'}, status=status.HTTP_400_BAD_REQUEST)
        
        check_method = request.data.get('check_method', 'MANUAL')
        
        booking.status = 'CHECKED_IN'
        booking.checked_in_at = timezone.now()
        booking.check_in_method = check_method
        booking.save()
        
        CheckInRecord.objects.create(
            booking=booking,
            check_type='IN',
            check_time=timezone.now(),
            check_method=check_method,
            operator=user
        )
        
        serializer = self.get_serializer(booking)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='check-out')
    def check_out(self, request, pk=None):
        booking = self.get_object()
        user = request.user
        
        if booking.status != 'CHECKED_IN':
            return Response({'detail': '仅已签到状态可签退'}, status=status.HTTP_400_BAD_REQUEST)
        
        if booking.checked_out_at:
            return Response({'detail': '已签退，请勿重复操作'}, status=status.HTTP_400_BAD_REQUEST)
        
        check_method = request.data.get('check_method', 'MANUAL')
        
        booking.status = 'COMPLETED'
        booking.checked_out_at = timezone.now()
        booking.save()
        
        CheckInRecord.objects.create(
            booking=booking,
            check_type='OUT',
            check_time=timezone.now(),
            check_method=check_method,
            operator=user
        )
        
        serializer = self.get_serializer(booking)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='my-bookings')
    def my_bookings(self, request):
        user = request.user
        status_filter = request.query_params.get('status')
        
        queryset = self.get_queryset().filter(user=user)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='upcoming')
    def upcoming_bookings(self, request):
        user = request.user
        now = timezone.now()
        today = now.date()
        
        queryset = self.get_queryset().filter(
            user=user,
            status__in=['PENDING', 'CONFIRMED', 'CHECKED_IN'],
            booking_date__gte=today
        ).order_by('booking_date', 'start_time')
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class CheckInRecordViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CheckInRecord.objects.select_related('booking', 'operator').all()
    serializer_class = CheckInRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        elif user.is_student or user.is_teacher:
            return queryset.filter(booking__user=user)
        
        return queryset.none()


class RoomMaintenanceViewSet(viewsets.ModelViewSet):
    queryset = RoomMaintenance.objects.select_related('room', 'operator').all()
    serializer_class = RoomMaintenanceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()

    def perform_create(self, serializer):
        serializer.save(operator=self.request.user)


class BookingBlacklistViewSet(viewsets.ModelViewSet):
    queryset = BookingBlacklist.objects.select_related('user', 'operator').all()
    serializer_class = BookingBlacklistSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        return [permissions.IsAdminUser()]

    def perform_create(self, serializer):
        serializer.save(operator=self.request.user)
