from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone
from .models import (
    InternshipPosition, InternshipApplication, InternshipAgreement,
    InternshipProgress, InternshipReport, DailyAttendance
)
from .serializers import (
    InternshipPositionSerializer, InternshipApplicationSerializer, InternshipAgreementSerializer,
    InternshipProgressSerializer, InternshipReportSerializer, DailyAttendanceSerializer
)
from users.models import StudentProfile, TeacherProfile, EnterpriseProfile, Major


class InternshipPositionViewSet(viewsets.ModelViewSet):
    queryset = InternshipPosition.objects.select_related('enterprise', 'approved_by').prefetch_related('majors').all()
    serializer_class = InternshipPositionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        elif user.is_enterprise:
            try:
                enterprise = user.enterprise_profile
                return queryset.filter(enterprise=enterprise)
            except EnterpriseProfile.DoesNotExist:
                return queryset.none()
        elif user.is_teacher:
            return queryset.filter(is_approved=True, status='PUBLISHED')
        elif user.is_student:
            return queryset.filter(is_approved=True, status='PUBLISHED', application_deadline__gte=timezone.now().date())
        
        return queryset.none()

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAuthenticated()]
        return super().get_permissions()

    def perform_create(self, serializer):
        user = self.request.user
        if user.is_enterprise:
            try:
                enterprise = user.enterprise_profile
                serializer.save(enterprise=enterprise)
            except EnterpriseProfile.DoesNotExist:
                pass
        else:
            serializer.save()

    @action(detail=False, methods=['get'], url_path='my-positions')
    def my_positions(self, request):
        user = request.user
        if not user.is_enterprise:
            return Response({'detail': '仅企业用户可查看'}, status=status.HTTP_403_FORBIDDEN)
        try:
            enterprise = user.enterprise_profile
            queryset = self.get_queryset().filter(enterprise=enterprise)
            serializer = self.get_serializer(queryset, many=True)
            return Response(serializer.data)
        except EnterpriseProfile.DoesNotExist:
            return Response({'detail': '企业档案不存在'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'], url_path='approve')
    def approve_position(self, request, pk=None):
        position = self.get_object()
        user = request.user
        
        if not (user.is_superuser or user.is_admin or user.is_career_center or user.is_teacher):
            return Response({'detail': '无权限审核'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            teacher = user.teacher_profile
            position.is_approved = True
            position.status = 'PUBLISHED'
            position.approved_by = teacher
            position.approved_at = timezone.now()
            position.save()
            serializer = self.get_serializer(position)
            return Response(serializer.data)
        except TeacherProfile.DoesNotExist:
            return Response({'detail': '教师档案不存在'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=['get'], url_path='match-positions')
    def match_positions(self, request):
        user = request.user
        if not user.is_student:
            return Response({'detail': '仅学生用户可查看匹配岗位'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            student = user.student_profile
            queryset = self.get_queryset().filter(is_approved=True, status='PUBLISHED')
            
            if student.major:
                queryset = queryset.filter(Q(majors=student.major) | Q(majors__isnull=True))
            
            positions = []
            for position in queryset:
                match_score = self._calculate_match_score(student, position)
                position.match_score = match_score
                positions.append(position)
            
            positions.sort(key=lambda x: x.match_score, reverse=True)
            serializer = self.get_serializer(positions, many=True)
            return Response(serializer.data)
        except StudentProfile.DoesNotExist:
            return Response({'detail': '学生档案不存在'}, status=status.HTTP_404_NOT_FOUND)

    def _calculate_match_score(self, student, position):
        score = 0.0
        if student.major and position.majors.filter(id=student.major.id).exists():
            score += 40
        if student.skills:
            student_skills = set(student.skills.lower().split(','))
            position_skills = set((position.skills_required or '').lower().split(','))
            common_skills = student_skills & position_skills
            if common_skills:
                score += min(30, len(common_skills) * 10)
        if student.grade:
            score += 10
        score += 20 * position.match_score_weight
        return min(score, 100)


class InternshipApplicationViewSet(viewsets.ModelViewSet):
    queryset = InternshipApplication.objects.select_related('student', 'position', 'handled_by').all()
    serializer_class = InternshipApplicationSerializer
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
        elif user.is_enterprise:
            try:
                enterprise = user.enterprise_profile
                return queryset.filter(position__enterprise=enterprise)
            except EnterpriseProfile.DoesNotExist:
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
                position = InternshipPosition.objects.get(id=self.request.data.get('position_id'))
                match_score = self._calculate_match_score(student, position)
                serializer.save(student=student, match_score=match_score)
            except (StudentProfile.DoesNotExist, InternshipPosition.DoesNotExist):
                pass

    def _calculate_match_score(self, student, position):
        score = 0.0
        if student.major and position.majors.filter(id=student.major.id).exists():
            score += 40
        if student.skills:
            student_skills = set(student.skills.lower().split(','))
            position_skills = set((position.skills_required or '').lower().split(','))
            common_skills = student_skills & position_skills
            if common_skills:
                score += min(30, len(common_skills) * 10)
        if student.grade:
            score += 10
        score += 20 * position.match_score_weight
        return min(score, 100)

    @action(detail=True, methods=['post'], url_path='update-status')
    def update_application_status(self, request, pk=None):
        application = self.get_object()
        user = request.user
        new_status = request.data.get('status')
        
        if new_status not in dict(InternshipApplication._meta.get_field('status').choices):
            return Response({'detail': '无效的状态值'}, status=status.HTTP_400_BAD_REQUEST)
        
        if user.is_enterprise:
            if new_status not in ['REVIEWING', 'INTERVIEW', 'ACCEPTED', 'REJECTED']:
                return Response({'detail': '无权限修改此状态'}, status=status.HTTP_403_FORBIDDEN)
        elif user.is_student:
            if new_status != 'WITHDRAWN':
                return Response({'detail': '仅可撤回申请'}, status=status.HTTP_403_FORBIDDEN)
        
        application.status = new_status
        application.updated_at = timezone.now()
        application.save()
        
        if new_status == 'ACCEPTED':
            self._create_agreement(application)
        
        serializer = self.get_serializer(application)
        return Response(serializer.data)

    def _create_agreement(self, application):
        agreement_number = f'IA{timezone.now().strftime("%Y%m%d")}{application.id:06d}'
        InternshipAgreement.objects.create(
            application=application,
            agreement_number=agreement_number,
            start_date=application.position.start_date or timezone.now().date(),
            end_date=application.position.end_date or timezone.now().date(),
            work_content=application.position.description,
            subsidy_amount=application.position.subsidy_amount
        )


class InternshipAgreementViewSet(viewsets.ModelViewSet):
    queryset = InternshipAgreement.objects.select_related('application', 'mentor').all()
    serializer_class = InternshipAgreementSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        elif user.is_student:
            try:
                student = user.student_profile
                return queryset.filter(application__student=student)
            except StudentProfile.DoesNotExist:
                return queryset.none()
        elif user.is_teacher:
            try:
                teacher = user.teacher_profile
                return queryset.filter(mentor=teacher)
            except TeacherProfile.DoesNotExist:
                return queryset.none()
        elif user.is_enterprise:
            try:
                enterprise = user.enterprise_profile
                return queryset.filter(application__position__enterprise=enterprise)
            except EnterpriseProfile.DoesNotExist:
                return queryset.none()
        
        return queryset.none()

    @action(detail=True, methods=['post'], url_path='sign')
    def sign_agreement(self, request, pk=None):
        agreement = self.get_object()
        user = request.user
        sign_type = request.data.get('sign_type')
        
        if sign_type == 'student' and user.is_student:
            agreement.student_sign_date = timezone.now().date()
        elif sign_type == 'enterprise' and user.is_enterprise:
            agreement.enterprise_sign_date = timezone.now().date()
        elif sign_type == 'school' and (user.is_teacher or user.is_admin or user.is_career_center):
            agreement.school_sign_date = timezone.now().date()
        else:
            return Response({'detail': '无权限签署'}, status=status.HTTP_403_FORBIDDEN)
        
        if agreement.student_sign_date and agreement.enterprise_sign_date and agreement.school_sign_date:
            agreement.is_signed = True
            self._create_progress(agreement)
        
        agreement.save()
        serializer = self.get_serializer(agreement)
        return Response(serializer.data)

    def _create_progress(self, agreement):
        total_weeks = agreement.application.position.duration_weeks or 12
        InternshipProgress.objects.create(
            agreement=agreement,
            total_weeks=total_weeks,
            weekly_reports_required=total_weeks,
            monthly_reports_required=total_weeks // 4
        )


class InternshipProgressViewSet(viewsets.ModelViewSet):
    queryset = InternshipProgress.objects.select_related('agreement').all()
    serializer_class = InternshipProgressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        elif user.is_student:
            try:
                student = user.student_profile
                return queryset.filter(agreement__application__student=student)
            except StudentProfile.DoesNotExist:
                return queryset.none()
        elif user.is_teacher:
            try:
                teacher = user.teacher_profile
                return queryset.filter(agreement__mentor=teacher)
            except TeacherProfile.DoesNotExist:
                return queryset.none()
        
        return queryset.none()

    @action(detail=True, methods=['post'], url_path='start')
    def start_internship(self, request, pk=None):
        progress = self.get_object()
        progress.status = 'IN_PROGRESS'
        progress.actual_start_date = timezone.now().date()
        progress.save()
        serializer = self.get_serializer(progress)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='complete')
    def complete_internship(self, request, pk=None):
        progress = self.get_object()
        progress.status = 'COMPLETED'
        progress.actual_end_date = timezone.now().date()
        progress.save()
        serializer = self.get_serializer(progress)
        return Response(serializer.data)


class InternshipReportViewSet(viewsets.ModelViewSet):
    queryset = InternshipReport.objects.select_related('progress', 'reviewed_by').all()
    serializer_class = InternshipReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        elif user.is_student:
            try:
                student = user.student_profile
                return queryset.filter(progress__agreement__application__student=student)
            except StudentProfile.DoesNotExist:
                return queryset.none()
        elif user.is_teacher:
            try:
                teacher = user.teacher_profile
                return queryset.filter(progress__agreement__mentor=teacher)
            except TeacherProfile.DoesNotExist:
                return queryset.none()
        
        return queryset.none()

    def perform_create(self, serializer):
        user = self.request.user
        progress_id = self.request.data.get('progress_id')
        
        try:
            progress = InternshipProgress.objects.get(id=progress_id)
            
            report_type = self.request.data.get('report_type')
            existing_reports = InternshipReport.objects.filter(
                progress=progress,
                report_type=report_type
            ).count()
            report_number = existing_reports + 1
            
            serializer.save(progress=progress, report_number=report_number)
        except InternshipProgress.DoesNotExist:
            pass

    @action(detail=True, methods=['post'], url_path='submit')
    def submit_report(self, request, pk=None):
        report = self.get_object()
        if report.due_date and timezone.now().date() > report.due_date:
            report.is_late = True
        report.status = 'SUBMITTED'
        report.save()
        serializer = self.get_serializer(report)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='review')
    def review_report(self, request, pk=None):
        report = self.get_object()
        user = request.user
        
        if not user.is_teacher:
            return Response({'detail': '仅教师可审核报告'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            teacher = user.teacher_profile
            report.status = request.data.get('status', 'APPROVED')
            report.mentor_feedback = request.data.get('mentor_feedback')
            report.mentor_score = request.data.get('mentor_score')
            report.reviewed_by = teacher
            report.reviewed_at = timezone.now()
            report.save()
            serializer = self.get_serializer(report)
            return Response(serializer.data)
        except TeacherProfile.DoesNotExist:
            return Response({'detail': '教师档案不存在'}, status=status.HTTP_404_NOT_FOUND)


class DailyAttendanceViewSet(viewsets.ModelViewSet):
    queryset = DailyAttendance.objects.select_related('progress').all()
    serializer_class = DailyAttendanceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        
        if user.is_superuser or user.is_admin or user.is_career_center:
            return queryset
        elif user.is_student:
            try:
                student = user.student_profile
                return queryset.filter(progress__agreement__application__student=student)
            except StudentProfile.DoesNotExist:
                return queryset.none()
        elif user.is_teacher:
            try:
                teacher = user.teacher_profile
                return queryset.filter(progress__agreement__mentor=teacher)
            except TeacherProfile.DoesNotExist:
                return queryset.none()
        
        return queryset.none()

    @action(detail=False, methods=['post'], url_path='check-in')
    def check_in(self, request):
        user = request.user
        if not user.is_student:
            return Response({'detail': '仅学生可签到'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            student = user.student_profile
            progress = InternshipProgress.objects.get(
                agreement__application__student=student,
                status='IN_PROGRESS'
            )
            
            today = timezone.now().date()
            attendance, created = DailyAttendance.objects.get_or_create(
                progress=progress,
                date=today
            )
            
            if attendance.check_in_time:
                return Response({'detail': '今日已签到'}, status=status.HTTP_400_BAD_REQUEST)
            
            attendance.check_in_time = timezone.now().time()
            attendance.save()
            
            serializer = self.get_serializer(attendance)
            return Response(serializer.data)
        except StudentProfile.DoesNotExist:
            return Response({'detail': '学生档案不存在'}, status=status.HTTP_404_NOT_FOUND)
        except InternshipProgress.DoesNotExist:
            return Response({'detail': '没有进行中的实习'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=['post'], url_path='check-out')
    def check_out(self, request):
        user = request.user
        if not user.is_student:
            return Response({'detail': '仅学生可签退'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            student = user.student_profile
            progress = InternshipProgress.objects.get(
                agreement__application__student=student,
                status='IN_PROGRESS'
            )
            
            today = timezone.now().date()
            attendance = DailyAttendance.objects.filter(
                progress=progress,
                date=today
            ).first()
            
            if not attendance:
                return Response({'detail': '今日未签到'}, status=status.HTTP_400_BAD_REQUEST)
            
            if attendance.check_out_time:
                return Response({'detail': '今日已签退'}, status=status.HTTP_400_BAD_REQUEST)
            
            attendance.check_out_time = timezone.now().time()
            attendance.save()
            
            serializer = self.get_serializer(attendance)
            return Response(serializer.data)
        except StudentProfile.DoesNotExist:
            return Response({'detail': '学生档案不存在'}, status=status.HTTP_404_NOT_FOUND)
        except InternshipProgress.DoesNotExist:
            return Response({'detail': '没有进行中的实习'}, status=status.HTTP_404_NOT_FOUND)
