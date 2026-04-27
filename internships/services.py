from django.db import transaction
from django.utils import timezone
from django.conf import settings
from internships.models import (
    InternshipPosition, InternshipApplication, InternshipAgreement,
    InternshipProgress, InternshipReport, DailyAttendance
)
from users.models import StudentProfile, TeacherProfile, EnterpriseProfile, Major
from budget.services import BudgetService
from notifications.services import NotificationService
import logging

logger = logging.getLogger(__name__)


class InternshipService:
    @staticmethod
    def calculate_match_score(student, position):
        score = 0.0
        
        if student.major and position.majors.filter(id=student.major.id).exists():
            score += 40
        
        if student.skills:
            student_skills = set(s.strip().lower() for s in student.skills.split(','))
            position_skills = set((position.skills_required or '').lower().split(','))
            position_skills = set(s.strip() for s in position_skills if s.strip())
            
            common_skills = student_skills & position_skills
            if common_skills:
                score += min(30, len(common_skills) * 10)
        
        if student.grade:
            score += 10
        
        score += 20 * position.match_score_weight
        
        return min(score, 100)

    @staticmethod
    @transaction.atomic
    def create_application(student, position, resume=None, cover_letter=None, 
                           additional_info=None):
        if InternshipApplication.objects.filter(student=student, position=position).exists():
            raise ValueError('您已申请过此岗位')
        
        match_score = InternshipService.calculate_match_score(student, position)
        
        application = InternshipApplication.objects.create(
            student=student,
            position=position,
            resume=resume,
            cover_letter=cover_letter,
            additional_info=additional_info,
            status='SUBMITTED',
            match_score=match_score
        )
        
        position.view_count += 1
        position.save()
        
        NotificationService.notify_internship_application_submitted(application)
        
        return application

    @staticmethod
    @transaction.atomic
    def update_application_status(application, new_status, comment=None, handler=None):
        old_status = application.status
        
        if old_status == new_status:
            return application
        
        valid_transitions = {
            'SUBMITTED': ['REVIEWING', 'REJECTED', 'WITHDRAWN'],
            'REVIEWING': ['INTERVIEW', 'ACCEPTED', 'REJECTED', 'WITHDRAWN'],
            'INTERVIEW': ['ACCEPTED', 'REJECTED', 'WITHDRAWN'],
            'ACCEPTED': [],
            'REJECTED': [],
            'WITHDRAWN': []
        }
        
        if new_status not in valid_transitions.get(old_status, []):
            raise ValueError(f'无法从 {old_status} 状态转换到 {new_status} 状态')
        
        application.status = new_status
        application.updated_at = timezone.now()
        
        if handler:
            application.handled_by = handler
            application.handled_at = timezone.now()
        
        if comment:
            if application.enterprise_comment is None:
                application.enterprise_comment = comment
            else:
                application.school_comment = comment
        
        application.save()
        
        NotificationService.notify_internship_application_status_changed(application, old_status)
        
        if new_status == 'ACCEPTED':
            InternshipService.create_agreement_from_application(application)
        
        return application

    @staticmethod
    @transaction.atomic
    def create_agreement_from_application(application):
        if hasattr(application, 'agreement'):
            return application.agreement
        
        agreement_number = f'IA{timezone.now().strftime("%Y%m%d")}{application.id:06d}'
        
        agreement = InternshipAgreement.objects.create(
            application=application,
            agreement_number=agreement_number,
            start_date=application.position.start_date or timezone.now().date(),
            end_date=application.position.end_date or timezone.now().date(),
            work_content=application.position.description,
            subsidy_amount=application.position.subsidy_amount
        )
        
        return agreement

    @staticmethod
    @transaction.atomic
    def sign_agreement(agreement, sign_type, signer=None):
        now = timezone.now().date()
        
        if sign_type == 'student':
            if agreement.student_sign_date:
                raise ValueError('学生已签署')
            agreement.student_sign_date = now
        elif sign_type == 'enterprise':
            if agreement.enterprise_sign_date:
                raise ValueError('企业已签署')
            agreement.enterprise_sign_date = now
        elif sign_type == 'school':
            if agreement.school_sign_date:
                raise ValueError('学校已签署')
            agreement.school_sign_date = now
        else:
            raise ValueError('无效的签署类型')
        
        was_signed = agreement.is_signed
        
        if agreement.student_sign_date and agreement.enterprise_sign_date and agreement.school_sign_date:
            agreement.is_signed = True
        
        agreement.save()
        
        if not was_signed and agreement.is_signed:
            InternshipService.create_progress_from_agreement(agreement)
            
            try:
                BudgetService.freeze_subsidy_for_agreement(agreement)
            except Exception as e:
                logger.error(f'Failed to freeze subsidy for agreement {agreement.id}: {e}')
        
        NotificationService.notify_agreement_signed(agreement, sign_type)
        
        return agreement

    @staticmethod
    @transaction.atomic
    def create_progress_from_agreement(agreement):
        if hasattr(agreement, 'progress'):
            return agreement.progress
        
        position = agreement.application.position
        total_weeks = position.duration_weeks or 12
        
        progress = InternshipProgress.objects.create(
            agreement=agreement,
            status='NOT_STARTED',
            total_weeks=total_weeks,
            weekly_reports_required=total_weeks,
            monthly_reports_required=total_weeks // 4
        )
        
        return progress

    @staticmethod
    @transaction.atomic
    def start_internship(progress):
        if progress.status != 'NOT_STARTED':
            raise ValueError('实习已开始或已结束')
        
        progress.status = 'IN_PROGRESS'
        progress.actual_start_date = timezone.now().date()
        progress.save()
        
        return progress

    @staticmethod
    @transaction.atomic
    def complete_internship(progress):
        if progress.status != 'IN_PROGRESS':
            raise ValueError('实习未在进行中')
        
        progress.status = 'COMPLETED'
        progress.actual_end_date = timezone.now().date()
        progress.save()
        
        frozen = getattr(progress.agreement, 'frozen_subsidy', None)
        if frozen and frozen.is_active:
            try:
                BudgetService.release_frozen_subsidy(frozen, '实习完成，释放剩余额度')
            except Exception as e:
                logger.error(f'Failed to release subsidy for progress {progress.id}: {e}')
        
        return progress

    @staticmethod
    @transaction.atomic
    def create_report(progress, report_type, title, content, attachments=None,
                      work_summary=None, problems_encountered=None, solutions=None,
                      next_plan=None, start_date=None, end_date=None, due_date=None):
        existing_reports = InternshipReport.objects.filter(
            progress=progress,
            report_type=report_type
        ).count()
        report_number = existing_reports + 1
        
        report = InternshipReport.objects.create(
            progress=progress,
            report_type=report_type,
            report_number=report_number,
            title=title,
            content=content,
            attachments=attachments,
            work_summary=work_summary,
            problems_encountered=problems_encountered,
            solutions=solutions,
            next_plan=next_plan,
            start_date=start_date,
            end_date=end_date,
            due_date=due_date,
            status='DRAFT'
        )
        
        return report

    @staticmethod
    @transaction.atomic
    def submit_report(report):
        if report.status != 'DRAFT':
            raise ValueError('仅草稿状态可提交')
        
        if report.due_date and timezone.now().date() > report.due_date:
            report.is_late = True
        
        report.status = 'SUBMITTED'
        report.save()
        
        NotificationService.notify_report_submitted(report)
        
        return report

    @staticmethod
    @transaction.atomic
    def review_report(report, reviewer, status, feedback=None, score=None):
        if report.status not in ['SUBMITTED', 'NEEDS_REVISION']:
            raise ValueError('当前状态不可审核')
        
        if status not in ['APPROVED', 'NEEDS_REVISION', 'REJECTED']:
            raise ValueError('无效的审核状态')
        
        report.status = status
        report.mentor_feedback = feedback
        report.mentor_score = score
        report.reviewed_by = reviewer
        report.reviewed_at = timezone.now()
        report.save()
        
        if status == 'APPROVED':
            report.progress.weekly_reports_submitted += 1
            report.progress.save()
        
        NotificationService.notify_report_reviewed(report)
        
        return report

    @staticmethod
    @transaction.atomic
    def check_in_attendance(progress):
        if progress.status != 'IN_PROGRESS':
            raise ValueError('实习未在进行中')
        
        today = timezone.now().date()
        now_time = timezone.now().time()
        
        attendance, created = DailyAttendance.objects.get_or_create(
            progress=progress,
            date=today
        )
        
        if attendance.check_in_time:
            raise ValueError('今日已签到')
        
        attendance.check_in_time = now_time
        attendance.save()
        
        return attendance

    @staticmethod
    @transaction.atomic
    def check_out_attendance(progress):
        if progress.status != 'IN_PROGRESS':
            raise ValueError('实习未在进行中')
        
        today = timezone.now().date()
        now_time = timezone.now().time()
        
        attendance = DailyAttendance.objects.filter(
            progress=progress,
            date=today
        ).first()
        
        if not attendance:
            raise ValueError('今日未签到')
        
        if attendance.check_out_time:
            raise ValueError('今日已签退')
        
        attendance.check_out_time = now_time
        attendance.save()
        
        return attendance

    @staticmethod
    def get_match_positions(student, limit=20):
        positions = InternshipPosition.objects.filter(
            is_approved=True,
            status='PUBLISHED',
            application_deadline__gte=timezone.now().date()
        )
        
        if student.major:
            positions = positions.filter(
                Q(majors=student.major) | Q(majors__isnull=True)
            )
        
        scored_positions = []
        for position in positions:
            score = InternshipService.calculate_match_score(student, position)
            scored_positions.append({
                'position': position,
                'match_score': score
            })
        
        scored_positions.sort(key=lambda x: x['match_score'], reverse=True)
        
        return scored_positions[:limit]
