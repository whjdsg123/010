from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import (
    InternshipPosition, InternshipApplication, InternshipAgreement,
    InternshipProgress, InternshipReport, DailyAttendance
)


@admin.register(InternshipPosition)
class InternshipPositionAdmin(admin.ModelAdmin):
    list_display = ('title', 'enterprise', 'internship_type', 'status', 'is_approved', 'application_deadline', 'created_at')
    list_filter = ('internship_type', 'status', 'is_approved')
    search_fields = ('title', 'enterprise__enterprise_name', 'description')
    filter_horizontal = ('majors',)
    ordering = ('-created_at',)
    readonly_fields = ('view_count', 'created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('enterprise', 'title', 'internship_type', 'status')}),
        (_('岗位详情'), {'fields': ('description', 'requirements', 'responsibilities')}),
        (_('薪资待遇'), {'fields': ('salary_range', 'subsidy_amount')}),
        (_('招聘信息'), {'fields': ('positions_count', 'application_deadline', 'majors', 'skills_required')}),
        (_('实习时间'), {'fields': ('start_date', 'end_date', 'duration_weeks', 'location')}),
        (_('审核信息'), {'fields': ('is_approved', 'approved_by', 'approved_at')}),
        (_('其他信息'), {'fields': ('view_count', 'match_score_weight', 'created_at', 'updated_at')}),
    )


@admin.register(InternshipApplication)
class InternshipApplicationAdmin(admin.ModelAdmin):
    list_display = ('student', 'position', 'status', 'match_score', 'created_at', 'updated_at')
    list_filter = ('status',)
    search_fields = ('student__user__username', 'student__user__first_name', 'student__user__last_name', 'position__title')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('申请信息'), {'fields': ('student', 'position')}),
        (_('申请材料'), {'fields': ('resume', 'cover_letter', 'additional_info')}),
        (_('匹配信息'), {'fields': ('match_score', 'match_reason')}),
        (_('面试信息'), {'fields': ('interview_time', 'interview_location', 'interview_feedback')}),
        (_('审核信息'), {'fields': ('status', 'enterprise_comment', 'school_comment', 'handled_by', 'handled_at')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(InternshipAgreement)
class InternshipAgreementAdmin(admin.ModelAdmin):
    list_display = ('agreement_number', 'application', 'is_signed', 'start_date', 'end_date', 'subsidy_amount')
    list_filter = ('is_signed',)
    search_fields = ('agreement_number', 'application__student__user__username')
    ordering = ('-created_at',)
    readonly_fields = ('agreement_number', 'created_at', 'updated_at')
    fieldsets = (
        (_('协议信息'), {'fields': ('agreement_number', 'application', 'agreement_file')}),
        (_('签署信息'), {'fields': ('is_signed', 'student_sign_date', 'enterprise_sign_date', 'school_sign_date')}),
        (_('实习内容'), {'fields': ('start_date', 'end_date', 'work_content')}),
        (_('补贴信息'), {'fields': ('subsidy_amount', 'payment_method')}),
        (_('指导教师'), {'fields': ('mentor', 'enterprise_mentor', 'enterprise_mentor_contact')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(InternshipProgress)
class InternshipProgressAdmin(admin.ModelAdmin):
    list_display = ('agreement', 'status', 'completed_weeks', 'total_weeks', 'attendance_rate', 'performance_score')
    list_filter = ('status',)
    search_fields = ('agreement__agreement_number', 'agreement__application__student__user__username')
    ordering = ('-updated_at',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('基本信息'), {'fields': ('agreement', 'status')}),
        (_('时间信息'), {'fields': ('actual_start_date', 'actual_end_date')}),
        (_('进度信息'), {'fields': ('completed_weeks', 'total_weeks', 'attendance_rate')}),
        (_('评分信息'), {'fields': ('performance_score', 'mentor_comment', 'enterprise_comment')}),
        (_('报告统计'), {'fields': ('weekly_reports_submitted', 'weekly_reports_required', 'monthly_reports_submitted', 'monthly_reports_required')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(InternshipReport)
class InternshipReportAdmin(admin.ModelAdmin):
    list_display = ('progress', 'report_type', 'report_number', 'title', 'status', 'is_late', 'created_at')
    list_filter = ('report_type', 'status', 'is_late')
    search_fields = ('title', 'progress__agreement__application__student__user__username')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('报告信息'), {'fields': ('progress', 'report_type', 'report_number', 'title')}),
        (_('报告内容'), {'fields': ('content', 'work_summary', 'problems_encountered', 'solutions', 'next_plan', 'attachments')}),
        (_('报告周期'), {'fields': ('start_date', 'end_date', 'due_date')}),
        (_('审核信息'), {'fields': ('status', 'is_late', 'mentor_feedback', 'mentor_score', 'enterprise_feedback', 'enterprise_score', 'reviewed_by', 'reviewed_at')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(DailyAttendance)
class DailyAttendanceAdmin(admin.ModelAdmin):
    list_display = ('progress', 'date', 'check_in_time', 'check_out_time', 'status', 'leave_type')
    list_filter = ('status', 'leave_type', 'date')
    search_fields = ('progress__agreement__application__student__user__username',)
    ordering = ('-date',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (_('考勤信息'), {'fields': ('progress', 'date')}),
        (_('签到签退'), {'fields': ('check_in_time', 'check_out_time')}),
        (_('状态信息'), {'fields': ('status', 'leave_type', 'leave_approved', 'remark')}),
        (_('时间信息'), {'fields': ('created_at', 'updated_at')}),
    )
