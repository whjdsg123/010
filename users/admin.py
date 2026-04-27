from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import (
    User, Department, Major, Grade,
    StudentProfile, TeacherProfile, EnterpriseProfile
)


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False
    verbose_name_plural = _('学生档案')


class TeacherProfileInline(admin.StackedInline):
    model = TeacherProfile
    can_delete = False
    verbose_name_plural = _('教师档案')


class EnterpriseProfileInline(admin.StackedInline):
    model = EnterpriseProfile
    can_delete = False
    verbose_name_plural = _('企业档案')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = []
    list_display = ('username', 'email', 'get_full_name', 'role', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-date_joined',)
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('个人信息'), {'fields': ('first_name', 'last_name', 'email', 'phone', 'avatar')}),
        (_('权限信息'), {'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('时间信息'), {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'role'),
        }),
    )

    def get_inlines(self, request, obj=None):
        if obj:
            if obj.role == 'STUDENT':
                return [StudentProfileInline]
            elif obj.role == 'TEACHER':
                return [TeacherProfileInline]
            elif obj.role == 'ENTERPRISE':
                return [EnterpriseProfileInline]
        return []


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'created_at')
    search_fields = ('code', 'name')
    ordering = ('code',)


@admin.register(Major)
class MajorAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'created_at')
    list_filter = ('department',)
    search_fields = ('code', 'name')
    ordering = ('code',)


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ('year', 'name', 'created_at')
    search_fields = ('year', 'name')
    ordering = ('-year',)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('student_id', 'get_user_name', 'major', 'grade', 'class_name', 'internship_status')
    list_filter = ('major', 'grade', 'internship_status')
    search_fields = ('student_id', 'user__username', 'user__first_name', 'user__last_name')
    ordering = ('student_id',)

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    get_user_name.short_description = _('姓名')


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = ('teacher_id', 'get_user_name', 'department', 'title', 'is_mentor')
    list_filter = ('department', 'title', 'is_mentor')
    search_fields = ('teacher_id', 'user__username', 'user__first_name', 'user__last_name')
    ordering = ('teacher_id',)

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    get_user_name.short_description = _('姓名')


@admin.register(EnterpriseProfile)
class EnterpriseProfileAdmin(admin.ModelAdmin):
    list_display = ('enterprise_name', 'industry', 'scale', 'is_verified', 'created_at')
    list_filter = ('industry', 'scale', 'is_verified')
    search_fields = ('enterprise_name', 'enterprise_code')
    ordering = ('-created_at',)
