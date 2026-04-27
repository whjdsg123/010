from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Department, Major, Grade, StudentProfile, TeacherProfile, EnterpriseProfile
)

User = get_user_model()


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ['id', 'code', 'name', 'description', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class MajorSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True)

    class Meta:
        model = Major
        fields = ['id', 'code', 'name', 'department', 'department_name', 'description', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class GradeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grade
        fields = ['id', 'year', 'name', 'created_at']
        read_only_fields = ['created_at']


class UserSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'role_display', 'phone', 'avatar',
            'is_active', 'date_joined'
        ]
        read_only_fields = ['username', 'is_active', 'date_joined']


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'first_name', 'last_name', 'role', 'phone']

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            role=validated_data.get('role', 'STUDENT'),
            phone=validated_data.get('phone', '')
        )
        return user


class StudentProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    major_name = serializers.CharField(source='major.name', read_only=True)
    grade_name = serializers.CharField(source='grade.name', read_only=True)
    internship_status_display = serializers.CharField(source='get_internship_status_display', read_only=True)

    class Meta:
        model = StudentProfile
        fields = [
            'id', 'user', 'student_id', 'major', 'major_name', 'grade', 'grade_name',
            'class_name', 'id_card', 'address', 'emergency_contact', 'emergency_phone',
            'skills', 'internship_status', 'internship_status_display', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']


class TeacherProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)

    class Meta:
        model = TeacherProfile
        fields = [
            'id', 'user', 'teacher_id', 'department', 'department_name',
            'title', 'position', 'is_mentor', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']


class EnterpriseProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = EnterpriseProfile
        fields = [
            'id', 'user', 'enterprise_name', 'enterprise_code', 'industry',
            'scale', 'address', 'contact_person', 'contact_phone',
            'description', 'is_verified', 'verified_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'is_verified', 'verified_at', 'created_at', 'updated_at']
