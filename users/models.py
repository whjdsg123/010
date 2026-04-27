from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


class UserRole(models.TextChoices):
    STUDENT = 'STUDENT', _('学生')
    TEACHER = 'TEACHER', _('教师')
    ENTERPRISE = 'ENTERPRISE', _('企业')
    ADMIN = 'ADMIN', _('管理员')
    CAREER_CENTER = 'CAREER_CENTER', _('就业指导中心')


class Department(models.Model):
    name = models.CharField(_('院系名称'), max_length=100)
    code = models.CharField(_('院系代码'), max_length=20, unique=True)
    description = models.TextField(_('院系描述'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('院系')
        verbose_name_plural = _('院系')
        ordering = ['code']

    def __str__(self):
        return self.name


class Major(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='majors', verbose_name=_('所属院系'))
    name = models.CharField(_('专业名称'), max_length=100)
    code = models.CharField(_('专业代码'), max_length=20, unique=True)
    description = models.TextField(_('专业描述'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('专业')
        verbose_name_plural = _('专业')
        ordering = ['code']

    def __str__(self):
        return f'{self.name} ({self.department.name})'


class Grade(models.Model):
    year = models.IntegerField(_('年级'), unique=True)
    name = models.CharField(_('年级名称'), max_length=50)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('年级')
        verbose_name_plural = _('年级')
        ordering = ['-year']

    def __str__(self):
        return self.name


class User(AbstractUser):
    role = models.CharField(_('角色'), max_length=20, choices=UserRole.choices, default=UserRole.STUDENT)
    phone = models.CharField(_('手机号'), max_length=20, blank=True, null=True)
    avatar = models.ImageField(_('头像'), upload_to='avatars/', blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('用户')
        verbose_name_plural = _('用户')

    def __str__(self):
        return f'{self.username} ({self.get_role_display()})'

    @property
    def is_student(self):
        return self.role == UserRole.STUDENT

    @property
    def is_teacher(self):
        return self.role == UserRole.TEACHER

    @property
    def is_enterprise(self):
        return self.role == UserRole.ENTERPRISE

    @property
    def is_admin(self):
        return self.role == UserRole.ADMIN

    @property
    def is_career_center(self):
        return self.role == UserRole.CAREER_CENTER


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile', verbose_name=_('用户'))
    student_id = models.CharField(_('学号'), max_length=20, unique=True)
    major = models.ForeignKey(Major, on_delete=models.SET_NULL, null=True, blank=True, related_name='students', verbose_name=_('专业'))
    grade = models.ForeignKey(Grade, on_delete=models.SET_NULL, null=True, blank=True, related_name='students', verbose_name=_('年级'))
    class_name = models.CharField(_('班级'), max_length=50, blank=True, null=True)
    id_card = models.CharField(_('身份证号'), max_length=18, blank=True, null=True)
    address = models.TextField(_('家庭住址'), blank=True, null=True)
    emergency_contact = models.CharField(_('紧急联系人'), max_length=50, blank=True, null=True)
    emergency_phone = models.CharField(_('紧急联系电话'), max_length=20, blank=True, null=True)
    skills = models.TextField(_('技能特长'), blank=True, null=True)
    internship_status = models.CharField(
        _('实习状态'),
        max_length=20,
        choices=[
            ('NOT_STARTED', _('未开始')),
            ('APPLYING', _('申请中')),
            ('IN_PROGRESS', _('实习中')),
            ('COMPLETED', _('已完成')),
        ],
        default='NOT_STARTED'
    )
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('学生档案')
        verbose_name_plural = _('学生档案')

    def __str__(self):
        return f'{self.user.get_full_name()} ({self.student_id})'


class TeacherProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile', verbose_name=_('用户'))
    teacher_id = models.CharField(_('工号'), max_length=20, unique=True)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='teachers', verbose_name=_('所属院系'))
    title = models.CharField(_('职称'), max_length=50, blank=True, null=True)
    position = models.CharField(_('职务'), max_length=100, blank=True, null=True)
    is_mentor = models.BooleanField(_('是否为实习指导教师'), default=False)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('教师档案')
        verbose_name_plural = _('教师档案')

    def __str__(self):
        return f'{self.user.get_full_name()} ({self.teacher_id})'


class EnterpriseProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='enterprise_profile', verbose_name=_('用户'))
    enterprise_name = models.CharField(_('企业名称'), max_length=200)
    enterprise_code = models.CharField(_('统一社会信用代码'), max_length=18, blank=True, null=True)
    industry = models.CharField(_('所属行业'), max_length=100, blank=True, null=True)
    scale = models.CharField(_('企业规模'), max_length=50, blank=True, null=True)
    address = models.TextField(_('企业地址'), blank=True, null=True)
    contact_person = models.CharField(_('联系人'), max_length=50, blank=True, null=True)
    contact_phone = models.CharField(_('联系电话'), max_length=20, blank=True, null=True)
    description = models.TextField(_('企业简介'), blank=True, null=True)
    is_verified = models.BooleanField(_('是否已认证'), default=False)
    verified_at = models.DateTimeField(_('认证时间'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('企业档案')
        verbose_name_plural = _('企业档案')

    def __str__(self):
        return self.enterprise_name
