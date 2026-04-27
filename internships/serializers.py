from rest_framework import serializers
from .models import (
    InternshipPosition, InternshipApplication, InternshipAgreement,
    InternshipProgress, InternshipReport, DailyAttendance
)
from users.serializers import (
    StudentProfileSerializer, TeacherProfileSerializer, EnterpriseProfileSerializer,
    MajorSerializer
)


class InternshipPositionSerializer(serializers.ModelSerializer):
    enterprise = EnterpriseProfileSerializer(read_only=True)
    enterprise_id = serializers.IntegerField(write_only=True, required=False)
    majors = MajorSerializer(many=True, read_only=True)
    major_ids = serializers.ListField(child=serializers.IntegerField(), write_only=True, required=False)
    internship_type_display = serializers.CharField(source='get_internship_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = InternshipPosition
        fields = [
            'id', 'enterprise', 'enterprise_id', 'title', 'description', 'requirements',
            'responsibilities', 'internship_type', 'internship_type_display', 'location',
            'salary_range', 'subsidy_amount', 'positions_count', 'application_deadline',
            'start_date', 'end_date', 'duration_weeks', 'majors', 'major_ids', 'skills_required',
            'status', 'status_display', 'is_approved', 'approved_by', 'approved_at',
            'view_count', 'match_score_weight', 'created_at', 'updated_at'
        ]
        read_only_fields = ['view_count', 'is_approved', 'approved_by', 'approved_at', 'created_at', 'updated_at']


class InternshipApplicationSerializer(serializers.ModelSerializer):
    student = StudentProfileSerializer(read_only=True)
    position = InternshipPositionSerializer(read_only=True)
    position_id = serializers.IntegerField(write_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = InternshipApplication
        fields = [
            'id', 'student', 'position', 'position_id', 'resume', 'cover_letter',
            'additional_info', 'status', 'status_display', 'match_score', 'match_reason',
            'interview_time', 'interview_location', 'interview_feedback', 'enterprise_comment',
            'school_comment', 'handled_by', 'handled_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['student', 'match_score', 'match_reason', 'handled_by', 'handled_at', 'created_at', 'updated_at']


class InternshipAgreementSerializer(serializers.ModelSerializer):
    application = InternshipApplicationSerializer(read_only=True)
    application_id = serializers.IntegerField(write_only=True, required=False)
    mentor = TeacherProfileSerializer(read_only=True)
    mentor_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = InternshipAgreement
        fields = [
            'id', 'application', 'application_id', 'agreement_number', 'student_sign_date',
            'enterprise_sign_date', 'school_sign_date', 'agreement_file', 'is_signed',
            'start_date', 'end_date', 'work_content', 'subsidy_amount', 'payment_method',
            'mentor', 'mentor_id', 'enterprise_mentor', 'enterprise_mentor_contact',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['agreement_number', 'created_at', 'updated_at']


class InternshipProgressSerializer(serializers.ModelSerializer):
    agreement = InternshipAgreementSerializer(read_only=True)
    agreement_id = serializers.IntegerField(write_only=True, required=False)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = InternshipProgress
        fields = [
            'id', 'agreement', 'agreement_id', 'status', 'status_display', 'actual_start_date',
            'actual_end_date', 'completed_weeks', 'total_weeks', 'attendance_rate',
            'performance_score', 'mentor_comment', 'enterprise_comment', 'weekly_reports_submitted',
            'weekly_reports_required', 'monthly_reports_submitted', 'monthly_reports_required',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class InternshipReportSerializer(serializers.ModelSerializer):
    progress = InternshipProgressSerializer(read_only=True)
    progress_id = serializers.IntegerField(write_only=True)
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = InternshipReport
        fields = [
            'id', 'progress', 'progress_id', 'report_type', 'report_type_display', 'report_number',
            'title', 'content', 'attachments', 'work_summary', 'problems_encountered',
            'solutions', 'next_plan', 'start_date', 'end_date', 'status', 'status_display',
            'mentor_feedback', 'mentor_score', 'enterprise_feedback', 'enterprise_score',
            'reviewed_by', 'reviewed_at', 'due_date', 'is_late', 'created_at', 'updated_at'
        ]
        read_only_fields = ['report_number', 'is_late', 'reviewed_by', 'reviewed_at', 'created_at', 'updated_at']


class DailyAttendanceSerializer(serializers.ModelSerializer):
    progress = InternshipProgressSerializer(read_only=True)
    progress_id = serializers.IntegerField(write_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    leave_type_display = serializers.CharField(source='get_leave_type_display', read_only=True)

    class Meta:
        model = DailyAttendance
        fields = [
            'id', 'progress', 'progress_id', 'date', 'check_in_time', 'check_out_time',
            'status', 'status_display', 'leave_type', 'leave_type_display', 'leave_approved',
            'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
