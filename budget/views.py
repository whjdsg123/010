from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.utils import timezone
from .models import (
    SubsidyStandard, BudgetAllocation, SubsidyFrozen,
    ReimbursementApplication, PaymentRecord, BudgetTransaction
)
from .serializers import (
    SubsidyStandardSerializer, BudgetAllocationSerializer, SubsidyFrozenSerializer,
    ReimbursementApplicationSerializer, PaymentRecordSerializer, BudgetTransactionSerializer
)
from users.models import StudentProfile, TeacherProfile
from internships.models import InternshipAgreement, InternshipProgress


class SubsidyStandardViewSet(viewsets.ModelViewSet):
    queryset = SubsidyStandard.objects.prefetch_related('majors', 'grades').all()
    serializer_class = SubsidyStandardSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()


class BudgetAllocationViewSet(viewsets.ModelViewSet):
    queryset = BudgetAllocation.objects.select_related('major', 'approved_by').all()
    serializer_class = BudgetAllocationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()

    @action(detail=True, methods=['post'], url_path='approve')
    def approve_allocation(self, request, pk=None):
        allocation = self.get_object()
        user = request.user
        
        if not (user.is_superuser or user.is_admin or user.is_career_center):
            return Response({'detail': '无权限审批'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            teacher = user.teacher_profile
            allocation.is_approved = True
            allocation.approved_by = teacher
            allocation.approved_at = timezone.now()
            allocation.save()
            
            BudgetTransaction.objects.create(
                budget_allocation=allocation,
                transaction_type='ALLOCATION',
                amount=allocation.total_budget,
                new_allocated=allocation.total_budget,
                description='预算分配审批通过',
                operator=teacher
            )
            
            serializer = self.get_serializer(allocation)
            return Response(serializer.data)
        except TeacherProfile.DoesNotExist:
            return Response({'detail': '教师档案不存在'}, status=status.HTTP_404_NOT_FOUND)


class SubsidyFrozenViewSet(viewsets.ModelViewSet):
    queryset = SubsidyFrozen.objects.select_related('student', 'agreement', 'standard', 'budget_allocation').all()
    serializer_class = SubsidyFrozenSerializer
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
        
        return queryset.none()

    @action(detail=True, methods=['post'], url_path='release')
    def release_frozen(self, request, pk=None):
        frozen = self.get_object()
        user = request.user
        
        if not (user.is_superuser or user.is_admin or user.is_career_center):
            return Response({'detail': '无权限操作'}, status=status.HTTP_403_FORBIDDEN)
        
        if not frozen.is_active:
            return Response({'detail': '该冻结记录已失效'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            teacher = user.teacher_profile
            frozen.is_active = False
            frozen.released_at = timezone.now()
            frozen.release_reason = request.data.get('reason', '手动释放')
            frozen.save()
            
            if frozen.budget_allocation:
                frozen.budget_allocation.frozen_amount -= frozen.frozen_amount
                frozen.budget_allocation.save()
                
                BudgetTransaction.objects.create(
                    budget_allocation=frozen.budget_allocation,
                    transaction_type='RELEASE',
                    amount=frozen.frozen_amount,
                    previous_frozen=frozen.budget_allocation.frozen_amount + frozen.frozen_amount,
                    new_frozen=frozen.budget_allocation.frozen_amount,
                    description=f'释放冻结额度: {frozen.release_reason}',
                    operator=teacher,
                    reference_id=frozen.id,
                    reference_type='SubsidyFrozen'
                )
            
            serializer = self.get_serializer(frozen)
            return Response(serializer.data)
        except TeacherProfile.DoesNotExist:
            return Response({'detail': '教师档案不存在'}, status=status.HTTP_404_NOT_FOUND)


class ReimbursementApplicationViewSet(viewsets.ModelViewSet):
    queryset = ReimbursementApplication.objects.select_related(
        'student', 'frozen_subsidy', 'progress', 'reviewer'
    ).all()
    serializer_class = ReimbursementApplicationSerializer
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
                return queryset.filter(progress__agreement__mentor=teacher)
            except TeacherProfile.DoesNotExist:
                pass
        
        return queryset.none()

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        frozen_subsidy_id = request.data.get('frozen_subsidy_id')
        requested_amount = request.data.get('requested_amount')
        
        try:
            frozen_subsidy = SubsidyFrozen.objects.get(id=frozen_subsidy_id)
            remaining_amount = frozen_subsidy.remaining_amount
            
            if float(requested_amount) > remaining_amount:
                return Response(
                    {'detail': f'申请金额超出剩余额度。剩余额度: {remaining_amount}, 申请金额: {requested_amount}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if frozen_subsidy.budget_allocation:
                budget_remaining = frozen_subsidy.budget_allocation.remaining_amount
                if float(requested_amount) > budget_remaining:
                    return Response(
                        {'detail': f'预算不足。剩余预算: {budget_remaining}, 申请金额: {requested_amount}'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            return super().create(request, *args, **kwargs)
        except SubsidyFrozen.DoesNotExist:
            return Response({'detail': '冻结记录不存在'}, status=status.HTTP_404_NOT_FOUND)

    def perform_create(self, serializer):
        user = self.request.user
        if user.is_student:
            try:
                student = user.student_profile
                serializer.save(student=student)
            except StudentProfile.DoesNotExist:
                pass

    @action(detail=True, methods=['post'], url_path='submit')
    def submit_application(self, request, pk=None):
        application = self.get_object()
        
        if application.status != 'DRAFT':
            return Response({'detail': '仅草稿状态可提交'}, status=status.HTTP_400_BAD_REQUEST)
        
        application.status = 'SUBMITTED'
        application.save()
        
        serializer = self.get_serializer(application)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='review')
    def review_application(self, request, pk=None):
        application = self.get_object()
        user = request.user
        
        if not (user.is_teacher or user.is_admin or user.is_career_center):
            return Response({'detail': '无权限审核'}, status=status.HTTP_403_FORBIDDEN)
        
        if application.status not in ['SUBMITTED', 'REVIEWING']:
            return Response({'detail': '当前状态不可审核'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            teacher = user.teacher_profile
            new_status = request.data.get('status')
            review_comment = request.data.get('review_comment')
            
            if new_status not in ['APPROVED', 'REJECTED', 'NEEDS_REVISION']:
                return Response({'detail': '无效的审核状态'}, status=status.HTTP_400_BAD_REQUEST)
            
            application.status = new_status
            application.reviewer = teacher
            application.review_comment = review_comment
            application.reviewed_at = timezone.now()
            application.save()
            
            if new_status == 'APPROVED':
                frozen_subsidy = application.frozen_subsidy
                frozen_subsidy.used_amount += application.requested_amount
                frozen_subsidy.save()
                
                if frozen_subsidy.budget_allocation:
                    budget = frozen_subsidy.budget_allocation
                    budget.frozen_amount -= application.requested_amount
                    budget.paid_amount += application.requested_amount
                    budget.save()
                    
                    BudgetTransaction.objects.create(
                        budget_allocation=budget,
                        transaction_type='PAYMENT',
                        amount=application.requested_amount,
                        previous_frozen=budget.frozen_amount + application.requested_amount,
                        previous_paid=budget.paid_amount - application.requested_amount,
                        new_frozen=budget.frozen_amount,
                        new_paid=budget.paid_amount,
                        description=f'报销申请审批通过: {application.application_number}',
                        operator=teacher,
                        reference_id=application.id,
                        reference_type='ReimbursementApplication'
                    )
            
            serializer = self.get_serializer(application)
            return Response(serializer.data)
        except TeacherProfile.DoesNotExist:
            return Response({'detail': '教师档案不存在'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'], url_path='pay')
    def pay_application(self, request, pk=None):
        application = self.get_object()
        user = request.user
        
        if not (user.is_superuser or user.is_admin or user.is_career_center):
            return Response({'detail': '无权限操作'}, status=status.HTTP_403_FORBIDDEN)
        
        if application.status != 'APPROVED':
            return Response({'detail': '仅审批通过状态可发放'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            teacher = user.teacher_profile
            payment_method = request.data.get('payment_method')
            transaction_id = request.data.get('transaction_id')
            paid_amount = request.data.get('paid_amount', application.requested_amount)
            
            application.status = 'PAID'
            application.paid_at = timezone.now()
            application.paid_amount = paid_amount
            application.payment_method = payment_method
            application.transaction_id = transaction_id
            application.save()
            
            PaymentRecord.objects.create(
                reimbursement=application,
                student=application.student,
                payment_type='SUBSIDY',
                amount=paid_amount,
                status='SUCCESS',
                payment_method=payment_method,
                transaction_id=transaction_id,
                completed_at=timezone.now(),
                description=f'实习补贴发放: {application.application_number}'
            )
            
            serializer = self.get_serializer(application)
            return Response(serializer.data)
        except TeacherProfile.DoesNotExist:
            return Response({'detail': '教师档案不存在'}, status=status.HTTP_404_NOT_FOUND)


class PaymentRecordViewSet(viewsets.ModelViewSet):
    queryset = PaymentRecord.objects.select_related('reimbursement', 'student').all()
    serializer_class = PaymentRecordSerializer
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
        
        return queryset.none()

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAdminUser()]
        return super().get_permissions()


class BudgetTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = BudgetTransaction.objects.select_related('budget_allocation', 'operator').all()
    serializer_class = BudgetTransactionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        return [permissions.IsAdminUser()]
