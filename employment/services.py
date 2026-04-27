from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.conf import settings
from employment.models import (
    EmploymentRecord, DuplicateCheckLog, EmploymentVerification,
    EmploymentArchive, EmploymentStatistics
)
from users.models import StudentProfile, TeacherProfile
from notifications.services import NotificationService
import logging

logger = logging.getLogger(__name__)


class EmploymentService:
    @staticmethod
    @transaction.atomic
    def create_employment_record(student, employment_type, company_name, position,
                                  company_address=None, company_industry=None, company_scale=None,
                                  company_nature=None, position_description=None, salary=None,
                                  start_date=None, contract_term=None, work_location=None,
                                  contact_person=None, contact_phone=None,
                                  offer_letter=None, employment_agreement=None,
                                  additional_documents=None, remark=None):
        record = EmploymentRecord.objects.create(
            student=student,
            employment_type=employment_type,
            company_name=company_name,
            company_address=company_address,
            company_industry=company_industry,
            company_scale=company_scale,
            company_nature=company_nature,
            position=position,
            position_description=position_description,
            salary=salary,
            start_date=start_date,
            contract_term=contract_term,
            work_location=work_location,
            contact_person=contact_person,
            contact_phone=contact_phone,
            offer_letter=offer_letter,
            employment_agreement=employment_agreement,
            additional_documents=additional_documents,
            remark=remark,
            status='DRAFT'
        )
        
        return record

    @staticmethod
    @transaction.atomic
    def submit_employment_record(record):
        if record.status != 'DRAFT':
            raise ValueError('仅草稿状态可提交')
        
        record.status = 'SUBMITTED'
        record.submitted_at = timezone.now()
        record.save()
        
        NotificationService.notify_employment_record_submitted(record)
        
        duplicates = EmploymentService.check_duplicates(record)
        
        log = DuplicateCheckLog.objects.create(
            record=record,
            check_type='AUTO',
            check_result='疑似重复' if duplicates else '无重复',
            is_duplicate=len(duplicates) > 0
        )
        
        if duplicates:
            log.duplicate_records.set(duplicates)
            log.save()
            
            record.is_duplicate = True
            record.duplicate_reason = '系统自动检测到疑似重复记录'
            record.status = 'DUPLICATE'
            record.duplicate_records.set(duplicates)
            record.save()
            
            NotificationService.notify_employment_duplicate_detected(record, duplicates)
        else:
            record.status = 'PENDING_REVIEW'
            record.save()
        
        return record

    @staticmethod
    def check_duplicates(record):
        student = record.student
        
        duplicate_records = EmploymentRecord.objects.filter(
            ~Q(id=record.id),
            Q(student=student) & Q(status__in=['SUBMITTED', 'PENDING_REVIEW', 'APPROVED', 'ARCHIVED']) |
            (Q(company_name__iexact=record.company_name) & Q(position__iexact=record.position) & 
             Q(status__in=['SUBMITTED', 'PENDING_REVIEW', 'APPROVED', 'ARCHIVED'])) |
            (Q(contact_phone=record.contact_phone) & Q(contact_phone__isnull=False) & 
             Q(status__in=['SUBMITTED', 'PENDING_REVIEW', 'APPROVED', 'ARCHIVED']))
        ).distinct()
        
        duplicates = []
        for dup in duplicate_records:
            if dup.student == student:
                duplicates.append(dup)
            elif (record.company_name and dup.company_name and 
                  record.company_name.lower() == dup.company_name.lower() and
                  record.position and dup.position and
                  record.position.lower() == dup.position.lower()):
                duplicates.append(dup)
            elif (record.contact_phone and dup.contact_phone and 
                  record.contact_phone == dup.contact_phone):
                duplicates.append(dup)
        
        return list(set(duplicates))

    @staticmethod
    @transaction.atomic
    def manual_check_duplicates(record, checked_by, search_params=None, mark_as_duplicate=False,
                                 duplicate_reason='', similarity_score=0.0):
        search_params = search_params or {}
        
        q_filters = ~Q(id=record.id)
        
        if search_params.get('student'):
            q_filters &= Q(student=record.student)
        if search_params.get('company_name'):
            q_filters &= Q(company_name__iexact=record.company_name)
        if search_params.get('position'):
            q_filters &= Q(position__iexact=record.position)
        if search_params.get('contact_phone'):
            q_filters &= Q(contact_phone=record.contact_phone)
        
        duplicate_records = EmploymentRecord.objects.filter(
            q_filters,
            status__in=['SUBMITTED', 'PENDING_REVIEW', 'APPROVED', 'ARCHIVED']
        )
        
        log = DuplicateCheckLog.objects.create(
            record=record,
            check_type='MANUAL',
            checked_by=checked_by,
            check_result='疑似重复' if mark_as_duplicate else '无重复',
            similarity_score=similarity_score,
            is_duplicate=mark_as_duplicate,
            operator_comment=duplicate_reason
        )
        
        if duplicate_records.exists():
            log.duplicate_records.set(duplicate_records)
            log.save()
        
        if mark_as_duplicate:
            record.is_duplicate = True
            record.duplicate_reason = duplicate_reason or '人工检测为重复记录'
            record.status = 'DUPLICATE'
            if duplicate_records.exists():
                record.duplicate_records.set(duplicate_records)
            record.save()
            
            NotificationService.notify_employment_duplicate_detected(record, list(duplicate_records))
        else:
            record.is_duplicate = False
            record.duplicate_reason = ''
            if record.status == 'DUPLICATE':
                record.status = 'PENDING_REVIEW'
            record.save()
        
        return log

    @staticmethod
    @transaction.atomic
    def review_employment_record(record, reviewer, status, comment=''):
        if record.status not in ['PENDING_REVIEW', 'DUPLICATE', 'CHECKING']:
            raise ValueError('当前状态不可审核')
        
        if status not in ['APPROVED', 'NEEDS_REVISION', 'REJECTED']:
            raise ValueError('无效的审核状态')
        
        record.status = status
        record.reviewer = reviewer
        record.review_comment = comment
        record.reviewed_at = timezone.now()
        
        if status == 'APPROVED':
            record.is_duplicate = False
            record.duplicate_reason = ''
        
        record.save()
        
        if status == 'APPROVED':
            EmploymentService.create_archive(record, reviewer)
        
        NotificationService.notify_employment_reviewed(record)
        
        return record

    @staticmethod
    @transaction.atomic
    def create_archive(record, archiver):
        if hasattr(record, 'archive'):
            return record.archive
        
        student = record.student
        major = student.major
        grade = student.grade
        academic_year = grade.name if grade else timezone.now().strftime('%Y')
        
        archive = EmploymentArchive.objects.create(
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
            archived_by=archiver,
            remark=record.remark
        )
        
        record.status = 'ARCHIVED'
        record.archived_at = timezone.now()
        record.save()
        
        return archive

    @staticmethod
    @transaction.atomic
    def verify_employment_record(record, verifier, verification_method, verification_result,
                                   contact_person=None, contact_position=None, contact_phone=None,
                                   is_verified=True, attachment=None, remark=''):
        verification, created = EmploymentVerification.objects.get_or_create(
            record=record,
            defaults={'verifier': verifier}
        )
        
        verification.verification_method = verification_method
        verification.verification_date = timezone.now().date()
        verification.verification_result = verification_result
        verification.contact_person = contact_person
        verification.contact_position = contact_position
        verification.contact_phone = contact_phone
        verification.is_verified = is_verified
        verification.attachment = attachment
        verification.remark = remark
        verification.save()
        
        if is_verified:
            record.verification_status = 'VERIFIED'
        else:
            record.verification_status = 'FAILED'
        record.save()
        
        if hasattr(record, 'archive'):
            record.archive.is_verified = is_verified
            record.archive.save()
        
        return verification

    @staticmethod
    @transaction.atomic
    def generate_statistics(academic_year, operator=None):
        archives = EmploymentArchive.objects.filter(academic_year=academic_year)
        
        total_students = archives.values('record__student').distinct().count()
        employed_count = archives.count()
        
        employment_rate = (employed_count / total_students * 100) if total_students > 0 else 0
        
        from django.db.models import Count
        
        type_counts = archives.values('employment_type').annotate(count=Count('id'))
        
        stats_dict = {
            'FULL_TIME': 0, 'PART_TIME': 0, 'ENTREPRENEURSHIP': 0,
            'FURTHER_STUDY': 0, 'ABROAD': 0, 'GOVERNMENT': 0,
            'MILITARY': 0, 'OTHER': 0
        }
        
        for item in type_counts:
            stats_dict[item['employment_type']] = item.get('count', 0)
        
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
        
        return stats

    @staticmethod
    def get_student_employment_summary(student):
        records = EmploymentRecord.objects.filter(student=student).order_by('-created_at')
        
        current_status = '未就业'
        latest_record = None
        
        if records.exists():
            latest_record = records.first()
            status_map = {
                'DRAFT': '草稿中',
                'SUBMITTED': '已提交',
                'CHECKING': '查重中',
                'PENDING_REVIEW': '待审核',
                'DUPLICATE': '疑似重复',
                'APPROVED': '已通过',
                'NEEDS_REVISION': '需修改',
                'REJECTED': '已驳回',
                'ARCHIVED': '已入库'
            }
            current_status = status_map.get(latest_record.status, current_status)
        
        return {
            'current_status': current_status,
            'latest_record': latest_record,
            'total_records': records.count(),
            'archived_count': records.filter(status='ARCHIVED').count(),
            'pending_count': records.filter(status__in=['PENDING_REVIEW', 'DUPLICATE', 'CHECKING']).count()
        }
