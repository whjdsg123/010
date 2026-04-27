from django.db import transaction
from django.utils import timezone
from django.conf import settings
from budget.models import (
    SubsidyStandard, BudgetAllocation, SubsidyFrozen,
    ReimbursementApplication, PaymentRecord, BudgetTransaction
)
from users.models import Major, Grade, StudentProfile, TeacherProfile
from internships.models import InternshipAgreement, InternshipProgress
from notifications.services import NotificationService
import logging

logger = logging.getLogger(__name__)


class BudgetService:
    @staticmethod
    def get_or_create_budget_allocation(major, academic_year=None):
        if academic_year is None:
            academic_year = timezone.now().strftime('%Y')
        
        try:
            return BudgetAllocation.objects.get(
                academic_year=academic_year,
                major=major
            )
        except BudgetAllocation.DoesNotExist:
            return None

    @staticmethod
    def find_applicable_standard(student, position=None):
        standards = SubsidyStandard.objects.filter(is_active=True)
        
        matching_standards = []
        for standard in standards:
            matches = True
            
            if standard.majors.exists() and student.major:
                if student.major not in standard.majors.all():
                    matches = False
            
            if standard.grades.exists() and student.grade:
                if student.grade not in standard.grades.all():
                    matches = False
            
            if matches:
                matching_standards.append(standard)
        
        if matching_standards:
            return matching_standards[0]
        
        return None

    @staticmethod
    @transaction.atomic
    def freeze_subsidy_for_agreement(agreement):
        student = agreement.application.student
        position = agreement.application.position
        
        if hasattr(agreement, 'frozen_subsidy') and agreement.frozen_subsidy.is_active:
            logger.info(f'Agreement {agreement.id} already has active frozen subsidy')
            return agreement.frozen_subsidy
        
        standard = BudgetService.find_applicable_standard(student, position)
        
        daily_amount = agreement.subsidy_amount
        expected_days = 90
        
        if standard:
            if not daily_amount:
                daily_amount = standard.daily_amount
            if standard.max_days:
                expected_days = standard.max_days
        
        if not daily_amount:
            daily_amount = position.subsidy_amount if position else 0
        
        frozen_amount = daily_amount * expected_days
        
        budget_allocation = None
        if student.major:
            budget_allocation = BudgetService.get_or_create_budget_allocation(student.major)
        
        if budget_allocation:
            available_amount = budget_allocation.remaining_amount
            if frozen_amount > available_amount:
                logger.warning(f'Budget insufficient for student {student.id}. Requested: {frozen_amount}, Available: {available_amount}')
                frozen_amount = available_amount
        
        if frozen_amount <= 0:
            logger.warning(f'No subsidy to freeze for student {student.id}')
            return None
        
        frozen = SubsidyFrozen.objects.create(
            student=student,
            agreement=agreement,
            standard=standard,
            budget_allocation=budget_allocation,
            daily_amount=daily_amount,
            expected_days=expected_days,
            frozen_amount=frozen_amount,
            is_active=True
        )
        
        if budget_allocation:
            budget_allocation.frozen_amount += frozen_amount
            budget_allocation.save()
            
            BudgetTransaction.objects.create(
                budget_allocation=budget_allocation,
                transaction_type='FREEZE',
                amount=frozen_amount,
                previous_frozen=budget_allocation.frozen_amount - frozen_amount,
                new_frozen=budget_allocation.frozen_amount,
                description=f'冻结实习补贴: 协议编号 {agreement.agreement_number}',
                reference_id=frozen.id,
                reference_type='SubsidyFrozen'
            )
        
        NotificationService.notify_subsidy_frozen(frozen)
        
        return frozen

    @staticmethod
    @transaction.atomic
    def release_frozen_subsidy(frozen, reason='手动释放'):
        if not frozen.is_active:
            return frozen
        
        frozen.is_active = False
        frozen.released_at = timezone.now()
        frozen.release_reason = reason
        frozen.save()
        
        budget_allocation = frozen.budget_allocation
        if budget_allocation:
            released_amount = frozen.frozen_amount - frozen.used_amount
            
            if released_amount > 0:
                budget_allocation.frozen_amount -= released_amount
                budget_allocation.save()
                
                BudgetTransaction.objects.create(
                    budget_allocation=budget_allocation,
                    transaction_type='RELEASE',
                    amount=released_amount,
                    previous_frozen=budget_allocation.frozen_amount + released_amount,
                    new_frozen=budget_allocation.frozen_amount,
                    description=f'释放冻结补贴: {reason}',
                    reference_id=frozen.id,
                    reference_type='SubsidyFrozen'
                )
        
        return frozen

    @staticmethod
    @transaction.atomic
    def create_reimbursement(student, frozen_subsidy, progress, start_date, end_date, 
                              days_count, daily_amount, requested_amount, title=None,
                              attachment=None, remark=None):
        if not frozen_subsidy.is_active:
            raise ValueError('冻结补贴已失效')
        
        if requested_amount > frozen_subsidy.remaining_amount:
            raise ValueError(
                f'申请金额超出剩余额度。剩余额度: {frozen_subsidy.remaining_amount}, '
                f'申请金额: {requested_amount}'
            )
        
        budget_allocation = frozen_subsidy.budget_allocation
        if budget_allocation and requested_amount > budget_allocation.remaining_amount:
            raise ValueError(
                f'预算不足。剩余预算: {budget_allocation.remaining_amount}, '
                f'申请金额: {requested_amount}'
            )
        
        reimbursement = ReimbursementApplication.objects.create(
            student=student,
            frozen_subsidy=frozen_subsidy,
            progress=progress,
            title=title or f'{student.user.get_full_name()} - 实习补贴报销',
            start_date=start_date,
            end_date=end_date,
            days_count=days_count,
            daily_amount=daily_amount,
            requested_amount=requested_amount,
            attachment=attachment,
            remark=remark,
            status='DRAFT'
        )
        
        return reimbursement

    @staticmethod
    @transaction.atomic
    def submit_reimbursement(reimbursement):
        if reimbursement.status != 'DRAFT':
            raise ValueError('仅草稿状态可提交')
        
        reimbursement.status = 'SUBMITTED'
        reimbursement.save()
        
        NotificationService.notify_reimbursement_submitted(reimbursement)
        
        return reimbursement

    @staticmethod
    @transaction.atomic
    def review_reimbursement(reimbursement, reviewer, status, comment=''):
        if reimbursement.status not in ['SUBMITTED', 'REVIEWING']:
            raise ValueError('当前状态不可审核')
        
        if status not in ['APPROVED', 'REJECTED', 'NEEDS_REVISION']:
            raise ValueError('无效的审核状态')
        
        reimbursement.status = status
        reimbursement.reviewer = reviewer
        reimbursement.review_comment = comment
        reimbursement.reviewed_at = timezone.now()
        
        if status == 'APPROVED':
            frozen_subsidy = reimbursement.frozen_subsidy
            frozen_subsidy.used_amount += reimbursement.requested_amount
            frozen_subsidy.save()
            
            budget_allocation = frozen_subsidy.budget_allocation
            if budget_allocation:
                budget_allocation.frozen_amount -= reimbursement.requested_amount
                budget_allocation.paid_amount += reimbursement.requested_amount
                budget_allocation.save()
                
                BudgetTransaction.objects.create(
                    budget_allocation=budget_allocation,
                    transaction_type='PAYMENT',
                    amount=reimbursement.requested_amount,
                    previous_frozen=budget_allocation.frozen_amount + reimbursement.requested_amount,
                    previous_paid=budget_allocation.paid_amount - reimbursement.requested_amount,
                    new_frozen=budget_allocation.frozen_amount,
                    new_paid=budget_allocation.paid_amount,
                    description=f'报销支付: 申请编号 {reimbursement.application_number}',
                    reference_id=reimbursement.id,
                    reference_type='ReimbursementApplication'
                )
        
        reimbursement.save()
        
        NotificationService.notify_reimbursement_status_changed(reimbursement, None)
        
        return reimbursement

    @staticmethod
    @transaction.atomic
    def pay_reimbursement(reimbursement, payment_method, transaction_id=None, 
                          paid_amount=None, operator=None):
        if reimbursement.status != 'APPROVED':
            raise ValueError('仅审批通过状态可发放')
        
        paid_amount = paid_amount or reimbursement.requested_amount
        
        reimbursement.status = 'PAID'
        reimbursement.paid_at = timezone.now()
        reimbursement.paid_amount = paid_amount
        reimbursement.payment_method = payment_method
        reimbursement.transaction_id = transaction_id
        reimbursement.save()
        
        PaymentRecord.objects.create(
            reimbursement=reimbursement,
            student=reimbursement.student,
            payment_type='SUBSIDY',
            amount=paid_amount,
            status='SUCCESS',
            payment_method=payment_method,
            transaction_id=transaction_id,
            completed_at=timezone.now(),
            description=f'实习补贴发放: {reimbursement.application_number}'
        )
        
        NotificationService.notify_reimbursement_status_changed(reimbursement, None)
        
        return reimbursement

    @staticmethod
    def check_budget_sufficiency(major, amount, academic_year=None):
        budget = BudgetService.get_or_create_budget_allocation(major, academic_year)
        
        if not budget:
            return False, '未找到预算分配记录'
        
        remaining = budget.remaining_amount
        
        if amount > remaining:
            return False, f'预算不足。剩余预算: {remaining}, 申请金额: {amount}'
        
        return True, f'预算充足。剩余预算: {remaining}'

    @staticmethod
    def get_student_subsidy_summary(student):
        frozen_records = SubsidyFrozen.objects.filter(student=student, is_active=True)
        
        total_frozen = sum(r.frozen_amount for r in frozen_records)
        total_used = sum(r.used_amount for r in frozen_records)
        total_remaining = sum(r.remaining_amount for r in frozen_records)
        
        reimbursements = ReimbursementApplication.objects.filter(student=student)
        total_requested = sum(r.requested_amount for r in reimbursements)
        total_paid = sum(r.paid_amount or 0 for r in reimbursements)
        
        return {
            'total_frozen': total_frozen,
            'total_used': total_used,
            'total_remaining': total_remaining,
            'total_requested': total_requested,
            'total_paid': total_paid,
            'frozen_records': frozen_records,
            'reimbursements': reimbursements
        }
