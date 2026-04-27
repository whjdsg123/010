from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import (
    EmploymentRecord, DuplicateCheckLog, EmploymentVerification,
    EmploymentArchive, EmploymentStatistics
)


@admin.register(EmploymentRecord)
class EmploymentRecordAdmin(admin.ModelAdmin):
    list_display = (
        'student', 'employment_type', 'company_name', 'position', 'status',
        'verification_status', 'is_duplicate', 'submitted_at', 'created_at'
    )
    list_filter = ('employment_type', 'status', 'verification_status', 'is_duplicate', 'company_industry')
    search_fields = (
        'student__user__username', 'student__user__first_name', 'student__user__last_name',
        'company_name', 'position'
    )
    readonly_fields = ('created_at', 'updated_at')
    filter_horizontal = ('duplicate_records',)
    fieldsets = (
        (_('基本信息'), {'fields': ('student', 'employment_type')}),
        (_('单位信息'), {
            'fields': ('company_name', 'company_address', 'company_industry', 'company_scale', 'company_nature')
        }),
        (_('岗位信息'), {'fields': ('position', 'position_description', 'salary', 'start_date', 'contract_term', 'work_location')}),
        (_('联系方式'), {'fields': ('contact_person', 'contact_phone')}),
        (_('证明材料'), {'fields': ('offer_letter', 'employment_agreement', 'additional_documents')}),
        (_('状态信息'), {'fields': ('status', 'verification_status', 'is_duplicate', 'duplicate_reason')}),
        (_('审核信息'), {'fields': ('submitted_at', 'reviewer', 'review_comment', 'reviewed_at', 'archived_at')}),
        (_('其他'), {'fields': ('remark', 'created_at', 'updated_at')}),
    )


@admin.register(DuplicateCheckLog)
class DuplicateCheckLogAdmin(admin.ModelAdmin):
    list_display = ('record', 'check_type', 'is_duplicate', 'similarity_score', 'created_at')
    list_filter = ('check_type', 'is_duplicate')
    search_fields = ('record__student__user__username', 'record__company_name')
    filter_horizontal = ('duplicate_records',)
    readonly_fields = ('created_at',)
    fieldsets = (
        (_('基本信息'), {'fields': ('record', 'check_type', 'checked_by')}),
        (_('查重结果'), {'fields': ('check_result', 'similarity_score', 'match_fields', 'is_duplicate')}),
        (_('关联记录'), {'fields': ('duplicate_records',)}),
        (_('其他'), {'fields': ('operator_comment', 'created_at')}),
    )


@admin.register(EmploymentVerification)
class EmploymentVerificationAdmin(admin.ModelAdmin):
    list_display = ('record', 'verifier', 'verification_method', 'verification_date', 'is_verified', 'created_at')
    list_filter = ('verification_method', 'is_verified')
    search_fields = ('record__student__user__username', 'record__company_name')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('record', 'verifier')}),
        (_('核实信息'), {
            'fields': ('verification_method', 'verification_date', 'verification_result', 'is_verified')
        }),
        (_('联系信息'), {'fields': ('contact_person', 'contact_position', 'contact_phone')}),
        (_('其他'), {'fields': ('attachment', 'remark', 'created_at', 'updated_at')}),
    )


@admin.register(EmploymentArchive)
class EmploymentArchiveAdmin(admin.ModelAdmin):
    list_display = ('archive_number', 'academic_year', 'major', 'employment_type', 'company_name', 'position', 'is_verified', 'created_at')
    list_filter = ('academic_year', 'major', 'employment_type', 'is_verified')
    search_fields = ('archive_number', 'company_name', 'position')
    readonly_fields = ('archive_number', 'created_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('record', 'archive_number', 'academic_year', 'major', 'grade')}),
        (_('就业信息'), {
            'fields': ('employment_type', 'company_name', 'company_industry', 'company_nature', 'position')
        }),
        (_('薪资地点'), {'fields': ('salary', 'work_location', 'start_date')}),
        (_('状态信息'), {'fields': ('is_verified', 'archived_by', 'remark', 'created_at')}),
    )


@admin.register(EmploymentStatistics)
class EmploymentStatisticsAdmin(admin.ModelAdmin):
    list_display = (
        'academic_year', 'total_students', 'employed_count', 'employment_rate',
        'full_time_count', 'further_study_count', 'average_salary', 'generated_at'
    )
    search_fields = ('academic_year',)
    readonly_fields = ('generated_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('academic_year', 'total_students')}),
        (_('就业数据'), {
            'fields': ('employed_count', 'employment_rate', 'average_salary', 'median_salary')
        }),
        (_('分类统计'), {
            'fields': (
                'full_time_count', 'part_time_count', 'entrepreneurship_count',
                'further_study_count', 'abroad_count', 'government_count',
                'military_count', 'other_count'
            )
        }),
        (_('分布数据'), {'fields': ('major_distribution', 'industry_distribution', 'region_distribution')}),
        (_('时间信息'), {'fields': ('generated_at', 'updated_at')}),
    )
