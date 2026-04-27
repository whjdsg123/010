from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import (
    EmploymentRecord, DuplicateCheckLog, EmploymentVerification,
    EmploymentArchive, EmploymentStatistics
)
from .serializers import (
    EmploymentRecordSerializer, DuplicateCheckLogSerializer, EmploymentVerificationSerializer,
    EmploymentArchiveSerializer, EmploymentStatisticsSerializer
)
from users.models import StudentProfile, TeacherProfile


class EmploymentRecordViewSet(viewsets.ModelViewSet):
    queryset = EmploymentRecord.objects.select_related(
        'student', 'reviewer'
    ).prefetch_related('duplicate_records').all()
    serializer_class = EmploymentRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        elif user.is_student:
            try:
                student = user.student_profile
                return queryset.filter(student=student)
            except StudentProfile.DoesNotExist:
                return queryset.none()
        elif user.is_teacher:
            try:
                teacher = user.teacher_profile
                if teacher.department:
                    return queryset.filter(student__major__department=teacher.department)
            except TeacherProfile.DoesNotExist:
                pass
        
        return queryset.none()

    def perform_create(self, serializer):
        user = self.request.user
        if user.is_student:
            try:
                student = user.student_profile
                serializer.save(student=student)
            except StudentProfile.DoesNotExist:
                pass

    @action(detail=True, methods=['post'], url_path='submit')
    def submit_record(self, request, pk=None):
        record = self.get_object()
        
        if record.status != 'DRAFT':
            return Response({'detail': '仅草稿状态可提交'}, status=status.HTTP_400_BAD_REQUEST)
        
        record.status = 'SUBMITTED'
        record.submitted_at = timezone.now()
        record.save()
        
        self._perform_duplicate_check(record)
        
        serializer = self.get_serializer(record)
        return Response(serializer.data)

    def _perform_duplicate_check(self, record):
        duplicate_records = EmploymentRecord.objects.filter(
            ~Q(id=record.id),
            Q(student=record.student) |
            Q(company_name__iexact=record.company_name) |
            Q(position__iexact=record.position) |
            Q(contact_phone=record.contact_phone)
        )
        
        is_duplicate = duplicate_records.exists()
        
        log = DuplicateCheckLog.objects.create(
            record=record,
            check_type='AUTO',
            check_result='疑似重复' if is_duplicate else '无重复',
            similarity_score=0.9 if is_duplicate else 0.0,
            is_duplicate=is_duplicate
        )
        
        if duplicate_records.exists():
            log.duplicate_records.set(duplicate_records)
        
        if is_duplicate:
            record.is_duplicate = True
            record.duplicate_reason = '系统自动检测到疑似重复记录'
            record.status = 'DUPLICATE'
            record.duplicate_records.set(duplicate_records)
            record.save()
        else:
            record.status = 'PENDING_REVIEW'
            record.save()

    @action(detail=True, methods=['post'], url_path='check-duplicate')
    def manual_duplicate_check(self, request, pk=None):
        record = self.get_object()
        user = request.user
        
        if not (user.is_superuser or user.is_admin or user.is_career_center or user.is_teacher):
            return Response({'detail': '无权限操作'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            teacher = user.teacher_profile
            
            search_params = request.data.get('search_params', {})
            q_filters = ~Q(id=record.id)
            
            if search_params.get('student'):
                q_filters &= Q(student=record.student)
            if search_params.get('company_name'):
                q_filters &= Q(company_name__iexact=record.company_name)
            if search_params.get('position'):
                q_filters &= Q(position__iexact=record.position)
            if search_params.get('contact_phone'):
                q_filters &= Q(contact_phone=record.contact_phone)
            
            duplicate_records = EmploymentRecord.objects.filter(q_filters)
            is_duplicate = duplicate_records.exists()
            
            log = DuplicateCheckLog.objects.create(
                record=record,
                check_type='MANUAL',
                checked_by=teacher,
                check_result='疑似重复' if is_duplicate else '无重复',
                similarity_score=float(request.data.get('similarity_score', 0.0)),
                is_duplicate=is_duplicate,
                operator_comment=request.data.get('comment', '')
            )
            
            if duplicate_records.exists():
                log.duplicate_records.set(duplicate_records)
            
            if request.data.get('mark_as_duplicate', False):
                record.is_duplicate = True
                record.duplicate_reason = request.data.get('duplicate_reason', '人工检测为重复记录')
                record.status = 'DUPLICATE'
                record.duplicate_records.set(duplicate_records)
                record.save()
            
            serializer = DuplicateCheckLogSerializer(log)
            return Response(serializer.data)
        except TeacherProfile.DoesNotExist:
            return Response({'detail': '教师档案不存在'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'], url_path='review')
    def review_record(self, request, pk=None):
        record = self.get_object()
        user = request.user
        
        if not (user.is_superuser or user.is_admin or user.is_career_center or user.is_teacher):
            return Response({'detail': '无权限审核'}, status=status.HTTP_403_FORBIDDEN)
        
        if record.status not in ['PENDING_REVIEW', 'DUPLICATE', 'CHECKING']:
            return Response({'detail': '当前状态不可审核'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            teacher = user.teacher_profile
            new_status = request.data.get('status')
            review_comment = request.data.get('review_comment')
            
            if new_status not in ['APPROVED', 'NEEDS_REVISION', 'REJECTED']:
                return Response({'detail': '无效的审核状态'}, status=status.HTTP_400_BAD_REQUEST)
            
            record.status = new_status
            record.reviewer = teacher
            record.review_comment = review_comment
            record.reviewed_at = timezone.now()
            
            if new_status == 'APPROVED':
                record.is_duplicate = False
                record.duplicate_reason = ''
            
            record.save()
            
            if new_status == 'APPROVED':
                self._create_archive(record, teacher)
            
            serializer = self.get_serializer(record)
            return Response(serializer.data)
        except TeacherProfile.DoesNotExist:
            return Response({'detail': '教师档案不存在'}, status=status.HTTP_404_NOT_FOUND)

    def _create_archive(self, record, teacher):
        try:
            student = record.student
            major = student.major
            grade = student.grade
            academic_year = grade.name if grade else timezone.now().strftime('%Y')
            
            EmploymentArchive.objects.create(
                record=record,
                academic_year=academic_year,
                major=major,
                grade=grade,
                employment_type=record.employment_type,
                company_name=record.company_name,
                company_industry=record.company_industry,
                company_nature=record.company_nature,
                position=record.position,
                salary=record.salary,
                work_location=record.work_location,
                start_date=record.start_date,
                is_verified=record.verification_status == 'VERIFIED',
                archived_by=teacher,
                remark=record.remark
            )
            
            record.status = 'ARCHIVED'
            record.archived_at = timezone.now()
            record.save()
        except Exception:
            pass

    @action(detail=True, methods=['post'], url_path='verify')
    def verify_record(self, request, pk=None):
        record = self.get_object()
        user = request.user
        
        if not (user.is_superuser or user.is_admin or user.is_career_center or user.is_teacher):
            return Response({'detail': '无权限核实'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            teacher = user.teacher_profile
            
            verification, created = EmploymentVerification.objects.get_or_create(
                record=record,
                defaults={'verifier': teacher}
            )
            
            verification.verification_method = request.data.get('verification_method')
            verification.verification_date = request.data.get('verification_date', timezone.now().date())
            verification.verification_result = request.data.get('verification_result')
            verification.contact_person = request.data.get('contact_person')
            verification.contact_position = request.data.get('contact_position')
            verification.contact_phone = request.data.get('contact_phone')
            verification.is_verified = request.data.get('is_verified', False)
            verification.remark = request.data.get('remark')
            verification.save()
            
            if verification.is_verified:
                record.verification_status = 'VERIFIED'
            else:
                record.verification_status = 'FAILED'
            record.save()
            
            serializer = EmploymentVerificationSerializer(verification)
            return Response(serializer.data)
        except TeacherProfile.DoesNotExist:
            return Response({'detail': '教师档案不存在'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=['get'], url_path='my-records')
    def my_records(self, request):
        user = request.user
        if not user.is_student:
            return Response({'detail': '仅学生用户可查看'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            student = user.student_profile
            queryset = self.get_queryset().filter(student=student)
            serializer = self.get_serializer(queryset, many=True)
            return Response(serializer.data)
        except StudentProfile.DoesNotExist:
            return Response({'detail': '学生档案不存在'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=['get'], url_path='pending-review')
    def pending_review(self, request):
        user = request.user
        if not (user.is_superuser or user.is_admin or user.is_career_center or user.is_teacher):
            return Response({'detail': '无权限查看'}, status=status.HTTP_403_FORBIDDEN)
        
        queryset = self.get_queryset().filter(status__in=['PENDING_REVIEW', 'DUPLICATE', 'CHECKING'])
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class DuplicateCheckLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DuplicateCheckLog.objects.select_related('record', 'checked_by').prefetch_related('duplicate_records').all()
    serializer_class = DuplicateCheckLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        return [permissions.IsAdminUser()]


class EmploymentVerificationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = EmploymentVerification.objects.select_related('record', 'verifier').all()
    serializer_class = EmploymentVerificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        elif user.is_student:
            try:
                student = user.student_profile
                return queryset.filter(record__student=student)
            except StudentProfile.DoesNotExist:
                return queryset.none()
        
        return queryset.none()


class EmploymentArchiveViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = EmploymentArchive.objects.select_related('record', 'major', 'grade', 'archived_by').all()
    serializer_class = EmploymentArchiveSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        elif user.is_student:
            try:
                student = user.student_profile
                return queryset.filter(record__student=student)
            except StudentProfile.DoesNotExist:
                return queryset.none()
        elif user.is_teacher:
            try:
                teacher = user.teacher_profile
                if teacher.department:
                    return queryset.filter(major__department=teacher.department)
            except TeacherProfile.DoesNotExist:
                pass
        
        return queryset.none()


class EmploymentStatisticsViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = EmploymentStatistics.objects.all()
    serializer_class = EmploymentStatisticsSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        return [permissions.IsAdminUser()]

    @action(detail=False, methods=['post'], url_path='generate')
    def generate_statistics(self, request):
        user = request.user
        if not (user.is_superuser or user.is_admin or user.is_career_center):
            return Response({'detail': '无权限操作'}, status=status.HTTP_403_FORBIDDEN)
        
        academic_year = request.data.get('academic_year', timezone.now().strftime('%Y'))
        
        from django.db.models import Count, Avg
        
        records = EmploymentArchive.objects.filter(academic_year=academic_year)
        
        total_students = records.values('record__student').distinct().count()
        employed_count = records.count()
        
        employment_rate = (employed_count / total_students * 100) if total_students > 0 else 0
        
        type_counts = records.values('employment_type').annotate(count=Count('id'))
        
        stats_dict = {
            'FULL_TIME': 0, 'PART_TIME': 0, 'ENTREPRENEURSHIP': 0,
            'FURTHER_STUDY': 0, 'ABROAD': 0, 'GOVERNMENT': 0,
            'MILITARY': 0, 'OTHER': 0
        }
        
        for item in type_counts:
            stats_dict[item['employment_type']] = item['count']
        
        stats, created = EmploymentStatistics.objects.update_or_create(
            academic_year=academic_year,
            defaults={
                'total_students': total_students,
                'employed_count': employed_count,
                'employment_rate': employment_rate,
                'full_time_count': stats_dict['FULL_TIME'],
                'part_time_count': stats_dict['PART_TIME'],
                'entrepreneurship_count': stats_dict['ENTREPRENEURSHIP'],
                'further_study_count': stats_dict['FURTHER_STUDY'],
                'abroad_count': stats_dict['ABROAD'],
                'government_count': stats_dict['GOVERNMENT'],
                'military_count': stats_dict['MILITARY'],
                'other_count': stats_dict['OTHER'],
            }
        )
        
        serializer = self.get_serializer(stats)
        return Response(serializer.data)
