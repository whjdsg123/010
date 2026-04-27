from rest_framework import serializers
from .models import (
    SubsidyStandard, BudgetAllocation, SubsidyFrozen,
    ReimbursementApplication, PaymentRecord, BudgetTransaction
)
from users.serializers import MajorSerializer, GradeSerializer, TeacherProfileSerializer, StudentProfileSerializer
from internships.serializers import InternshipAgreementSerializer, InternshipProgressSerializer


class SubsidyStandardSerializer(serializers.ModelSerializer):
    majors = MajorSerializer(many=True, read_only=True)
    major_ids = serializers.ListField(child=serializers.IntegerField(), write_only=True, required=False)
    grades = GradeSerializer(many=True, read_only=True)
    grade_ids = serializers.ListField(child=serializers.IntegerField(), write_only=True, required=False)

    class Meta:
        model = SubsidyStandard
        fields = [
            'id', 'name', 'description', 'majors', 'major_ids', 'grades', 'grade_ids',
            'daily_amount', 'weekly_amount', 'monthly_amount', 'total_max_amount',
            'max_days', 'max_weeks', 'max_months', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class BudgetAllocationSerializer(serializers.ModelSerializer):
    major = MajorSerializer(read_only=True)
    major_id = serializers.IntegerField(write_only=True)
    approved_by = TeacherProfileSerializer(read_only=True)

    class Meta:
        model = BudgetAllocation
        fields = [
            'id', 'academic_year', 'major', 'major_id', 'total_budget', 'allocated_amount',
            'frozen_amount', 'paid_amount', 'remaining_amount', 'description',
            'approved_by', 'is_approved', 'approved_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['remaining_amount', 'approved_by', 'is_approved', 'approved_at', 'created_at', 'updated_at']


class SubsidyFrozenSerializer(serializers.ModelSerializer):
    student = StudentProfileSerializer(read_only=True)
    agreement = InternshipAgreementSerializer(read_only=True)
    standard = SubsidyStandardSerializer(read_only=True)
    budget_allocation = BudgetAllocationSerializer(read_only=True)

    class Meta:
        model = SubsidyFrozen
        fields = [
            'id', 'student', 'agreement', 'standard', 'budget_allocation',
            'daily_amount', 'expected_days', 'frozen_amount', 'used_amount',
            'remaining_amount', 'is_active', 'released_at', 'release_reason',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['student', 'agreement', 'remaining_amount', 'created_at', 'updated_at']


class ReimbursementApplicationSerializer(serializers.ModelSerializer):
    student = StudentProfileSerializer(read_only=True)
    frozen_subsidy = SubsidyFrozenSerializer(read_only=True)
    frozen_subsidy_id = serializers.IntegerField(write_only=True)
    progress = InternshipProgressSerializer(read_only=True)
    progress_id = serializers.IntegerField(write_only=True)
    reviewer = TeacherProfileSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ReimbursementApplication
        fields = [
            'id', 'student', 'frozen_subsidy', 'frozen_subsidy_id', 'progress', 'progress_id',
            'application_number', 'title', 'start_date', 'end_date', 'days_count',
            'daily_amount', 'requested_amount', 'attachment', 'remark', 'status', 'status_display',
            'reviewer', 'review_comment', 'reviewed_at', 'paid_at', 'paid_amount',
            'payment_method', 'transaction_id', 'created_at', 'updated_at'
        ]
        read_only_fields = ['application_number', 'student', 'reviewer', 'review_comment', 'reviewed_at',
                            'paid_at', 'paid_amount', 'payment_method', 'transaction_id', 'created_at', 'updated_at']


class PaymentRecordSerializer(serializers.ModelSerializer):
    student = StudentProfileSerializer(read_only=True)
    reimbursement = ReimbursementApplicationSerializer(read_only=True)
    payment_type_display = serializers.CharField(source='get_payment_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = PaymentRecord
        fields = [
            'id', 'reimbursement', 'student', 'payment_type', 'payment_type_display',
            'amount', 'status', 'status_display', 'payment_method', 'transaction_id',
            'bank_account', 'bank_name', 'recipient_name', 'description', 'initiated_at',
            'completed_at', 'failed_reason', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class BudgetTransactionSerializer(serializers.ModelSerializer):
    budget_allocation = BudgetAllocationSerializer(read_only=True)
    operator = TeacherProfileSerializer(read_only=True)
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)

    class Meta:
        model = BudgetTransaction
        fields = [
            'id', 'budget_allocation', 'transaction_type', 'transaction_type_display',
            'amount', 'previous_allocated', 'previous_frozen', 'previous_paid',
            'new_allocated', 'new_frozen', 'new_paid', 'reference_id', 'reference_type',
            'description', 'operator', 'created_at'
        ]
        read_only_fields = ['created_at']
