from rest_framework import serializers
from .models import (
    EmploymentRecord, DuplicateCheckLog, EmploymentVerification,
    EmploymentArchive, EmploymentStatistics
)
from users.serializers import StudentProfileSerializer, TeacherProfileSerializer, MajorSerializer, GradeSerializer


class EmploymentRecordSerializer(serializers.ModelSerializer):
    student = StudentProfileSerializer(read_only=True)
    reviewer = TeacherProfileSerializer(read_only=True)
    employment_type_display = serializers.CharField(source='get_employment_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    verification_status_display = serializers.CharField(source='get_verification_status_display', read_only=True)

    class Meta:
        model = EmploymentRecord
        fields = [
            'id', 'student', 'employment_type', 'employment_type_display', 'company_name',
            'company_address', 'company_industry', 'company_scale', 'company_nature',
            'position', 'position_description', 'salary', 'start_date', 'contract_term',
            'work_location', 'contact_person', 'contact_phone', 'offer_letter',
            'employment_agreement', 'additional_documents', 'status', 'status_display',
            'verification_status', 'verification_status_display', 'is_duplicate',
            'duplicate_reason', 'submitted_at', 'reviewer', 'review_comment', 'reviewed_at',
            'archived_at', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'student', 'reviewer', 'is_duplicate', 'duplicate_reason', 'submitted_at',
            'review_comment', 'reviewed_at', 'archived_at', 'created_at', 'updated_at'
        ]


class DuplicateCheckLogSerializer(serializers.ModelSerializer):
    record = EmploymentRecordSerializer(read_only=True)
    checked_by = TeacherProfileSerializer(read_only=True)
    check_type_display = serializers.CharField(source='get_check_type_display', read_only=True)
    duplicate_records = EmploymentRecordSerializer(many=True, read_only=True)

    class Meta:
        model = DuplicateCheckLog
        fields = [
            'id', 'record', 'check_type', 'check_type_display', 'checked_by',
            'duplicate_records', 'check_result', 'similarity_score', 'match_fields',
            'is_duplicate', 'operator_comment', 'created_at'
        ]
        read_only_fields = ['created_at']


class EmploymentVerificationSerializer(serializers.ModelSerializer):
    record = EmploymentRecordSerializer(read_only=True)
    verifier = TeacherProfileSerializer(read_only=True)
    verification_method_display = serializers.CharField(source='get_verification_method_display', read_only=True)

    class Meta:
        model = EmploymentVerification
        fields = [
            'id', 'record', 'verifier', 'verification_method', 'verification_method_display',
            'verification_date', 'verification_result', 'contact_person', 'contact_position',
            'contact_phone', 'is_verified', 'attachment', 'remark', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class EmploymentArchiveSerializer(serializers.ModelSerializer):
    record = EmploymentRecordSerializer(read_only=True)
    major = MajorSerializer(read_only=True)
    grade = GradeSerializer(read_only=True)
    archived_by = TeacherProfileSerializer(read_only=True)
    employment_type_display = serializers.CharField(source='get_employment_type_display', read_only=True)

    class Meta:
        model = EmploymentArchive
        fields = [
            'id', 'record', 'archive_number', 'academic_year', 'major', 'grade',
            'employment_type', 'employment_type_display', 'company_name', 'company_industry',
            'company_nature', 'position', 'salary', 'work_location', 'start_date',
            'is_verified', 'archived_by', 'remark', 'created_at'
        ]
        read_only_fields = ['archive_number', 'created_at']


class EmploymentStatisticsSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmploymentStatistics
        fields = [
            'id', 'academic_year', 'total_students', 'employed_count', 'employment_rate',
            'full_time_count', 'part_time_count', 'entrepreneurship_count', 'further_study_count',
            'abroad_count', 'government_count', 'military_count', 'other_count',
            'average_salary', 'median_salary', 'major_distribution', 'industry_distribution',
            'region_distribution', 'generated_at', 'updated_at'
        ]
        read_only_fields = ['generated_at', 'updated_at']
