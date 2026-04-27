from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import (
    SubsidyStandard, BudgetAllocation, SubsidyFrozen,
    ReimbursementApplication, PaymentRecord, BudgetTransaction
)


@admin.register(SubsidyStandard)
class SubsidyStandardAdmin(admin.ModelAdmin):
    list_display = ('name', 'daily_amount', 'weekly_amount', 'monthly_amount', 'total_max_amount', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'description')
    filter_horizontal = ('majors', 'grades')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('name', 'description', 'is_active')}),
        (_('适用范围'), {'fields': ('majors', 'grades')}),
        (_('补贴标准'), {'fields': ('daily_amount', 'weekly_amount', 'monthly_amount', 'total_max_amount')}),
        (_('限制条件'), {'fields': ('max_days', 'max_weeks', 'max_months')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(BudgetAllocation)
class BudgetAllocationAdmin(admin.ModelAdmin):
    list_display = ('academic_year', 'major', 'total_budget', 'allocated_amount', 'frozen_amount', 'paid_amount', 'remaining_amount', 'is_approved')
    list_filter = ('academic_year', 'major', 'is_approved')
    search_fields = ('academic_year', 'major__name', 'description')
    readonly_fields = ('remaining_amount', 'created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('academic_year', 'major', 'description')}),
        (_('预算金额'), {'fields': ('total_budget', 'allocated_amount', 'frozen_amount', 'paid_amount', 'remaining_amount')}),
        (_('审批信息'), {'fields': ('is_approved', 'approved_by', 'approved_at')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(SubsidyFrozen)
class SubsidyFrozenAdmin(admin.ModelAdmin):
    list_display = ('student', 'agreement', 'standard', 'frozen_amount', 'used_amount', 'remaining_amount', 'is_active', 'created_at')
    list_filter = ('is_active', 'standard')
    search_fields = ('student__user__username', 'student__user__first_name', 'student__user__last_name', 'agreement__agreement_number')
    readonly_fields = ('remaining_amount', 'created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('student', 'agreement', 'standard', 'budget_allocation')}),
        (_('冻结金额'), {'fields': ('daily_amount', 'expected_days', 'frozen_amount', 'used_amount', 'remaining_amount')}),
        (_('状态信息'), {'fields': ('is_active', 'released_at', 'release_reason')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(ReimbursementApplication)
class ReimbursementApplicationAdmin(admin.ModelAdmin):
    list_display = ('application_number', 'student', 'title', 'requested_amount', 'status', 'start_date', 'end_date', 'created_at')
    list_filter = ('status',)
    search_fields = ('application_number', 'student__user__username', 'title')
    readonly_fields = ('application_number', 'created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('application_number', 'student', 'frozen_subsidy', 'progress')}),
        (_('申请信息'), {'fields': ('title', 'start_date', 'end_date', 'days_count', 'daily_amount', 'requested_amount')}),
        (_('附件备注'), {'fields': ('attachment', 'remark')}),
        (_('审核信息'), {'fields': ('status', 'reviewer', 'review_comment', 'reviewed_at')}),
        (_('发放信息'), {'fields': ('paid_at', 'paid_amount', 'payment_method', 'transaction_id')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(PaymentRecord)
class PaymentRecordAdmin(admin.ModelAdmin):
    list_display = ('student', 'payment_type', 'amount', 'status', 'payment_method', 'transaction_id', 'created_at')
    list_filter = ('payment_type', 'status')
    search_fields = ('student__user__username', 'transaction_id', 'description')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('reimbursement', 'student', 'payment_type', 'amount')}),
        (_('支付信息'), {'fields': ('status', 'payment_method', 'transaction_id')}),
        (_('收款人信息'), {'fields': ('bank_account', 'bank_name', 'recipient_name')}),
        (_('时间信息'), {'fields': ('initiated_at', 'completed_at', 'failed_reason', 'created_at', 'updated_at')}),
        (_('说明'), {'fields': ('description',)}),
    )


@admin.register(BudgetTransaction)
class BudgetTransactionAdmin(admin.ModelAdmin):
    list_display = ('budget_allocation', 'transaction_type', 'amount', 'operator', 'created_at')
    list_filter = ('transaction_type',)
    search_fields = ('budget_allocation__academic_year', 'description')
    readonly_fields = ('created_at',)
    fieldsets = (
        (_('基本信息'), {'fields': ('budget_allocation', 'transaction_type', 'amount')}),
        (_('变更信息'), {'fields': ('previous_allocated', 'previous_frozen', 'previous_paid', 'new_allocated', 'new_frozen', 'new_paid')}),
        (_('关联信息'), {'fields': ('reference_id', 'reference_type', 'description')}),
        (_('操作信息'), {'fields': ('operator', 'created_at')}),
    )
