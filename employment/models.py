from django.db import models
from django.utils.translation import gettext_lazy as _
from users.models import StudentProfile, TeacherProfile, Major, Grade


class EmploymentType(models.TextChoices):
    FULL_TIME = 'FULL_TIME', _('全职就业')
    PART_TIME = 'PART_TIME', _('兼职就业')
    INTERNSHIP = 'INTERNSHIP', _('实习就业')
    ENTREPRENEURSHIP = 'ENTREPRENEURSHIP', _('自主创业')
    FURTHER_STUDY = 'FURTHER_STUDY', _('升学')
    ABROAD = 'ABROAD', _('出国深造')
    GOVERNMENT = 'GOVERNMENT', _('公务员')
    MILITARY = 'MILITARY', _('应征入伍')
    OTHER = 'OTHER', _('其他')


class EmploymentStatus(models.TextChoices):
    DRAFT = 'DRAFT', _('草稿')
    SUBMITTED = 'SUBMITTED', _('已提交')
    CHECKING = 'CHECKING', _('查重中')
    PENDING_REVIEW = 'PENDING_REVIEW', _('待审核')
    DUPLICATE = 'DUPLICATE', _('疑似重复')
    APPROVED = 'APPROVED', _('已通过')
    NEEDS_REVISION = 'NEEDS_REVISION', _('需修改')
    REJECTED = 'REJECTED', _('已驳回')
    ARCHIVED = 'ARCHIVED', _('已入库')


class VerificationStatus(models.TextChoices):
    UNVERIFIED = 'UNVERIFIED', _('未核实')
    VERIFYING = 'VERIFYING', _('核实中')
    VERIFIED = 'VERIFIED', _('已核实')
    FAILED = 'FAILED', _('核实失败')


class EmploymentRecord(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='employment_records', verbose_name=_('学生'))
    employment_type = models.CharField(_('就业类型'), max_length=20, choices=EmploymentType.choices, default=EmploymentType.FULL_TIME)
    company_name = models.CharField(_('单位名称'), max_length=200)
    company_address = models.TextField(_('单位地址'), blank=True, null=True)
    company_industry = models.CharField(_('所属行业'), max_length=100, blank=True, null=True)
    company_scale = models.CharField(_('单位规模'), max_length=50, blank=True, null=True)
    company_nature = models.CharField(_('单位性质'), max_length=50, blank=True, null=True)
    position = models.CharField(_('岗位名称'), max_length=100)
    position_description = models.TextField(_('岗位描述'), blank=True, null=True)
    salary = models.CharField(_('薪资待遇'), max_length=100, blank=True, null=True)
    start_date = models.DateField(_('入职日期'), blank=True, null=True)
    contract_term = models.CharField(_('合同期限'), max_length=50, blank=True, null=True)
    work_location = models.CharField(_('工作地点'), max_length=200, blank=True, null=True)
    contact_person = models.CharField(_('单位联系人'), max_length=50, blank=True, null=True)
    contact_phone = models.CharField(_('联系电话'), max_length=20, blank=True, null=True)
    offer_letter = models.FileField(_('录用证明'), upload_to='employment/offers/', blank=True, null=True)
    employment_agreement = models.FileField(_('就业协议'), upload_to='employment/agreements/', blank=True, null=True)
    additional_documents = models.FileField(_('其他证明材料'), upload_to='employment/other/', blank=True, null=True)
    status = models.CharField(_('状态'), max_length=20, choices=EmploymentStatus.choices, default=EmploymentStatus.DRAFT)
    verification_status = models.CharField(_('核实状态'), max_length=20, choices=VerificationStatus.choices, default=VerificationStatus.UNVERIFIED)
    is_duplicate = models.BooleanField(_('是否疑似重复'), default=False)
    duplicate_reason = models.TextField(_('重复原因'), blank=True, null=True)
    duplicate_records = models.ManyToManyField('self', symmetrical=False, blank=True, verbose_name=_('疑似重复记录'))
    submitted_at = models.DateTimeField(_('提交时间'), blank=True, null=True)
    reviewer = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_employment_records', verbose_name=_('审核人'))
    review_comment = models.TextField(_('审核意见'), blank=True, null=True)
    reviewed_at = models.DateTimeField(_('审核时间'), blank=True, null=True)
    archived_at = models.DateTimeField(_('入库时间'), blank=True, null=True)
    remark = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('就业成果记录')
        verbose_name_plural = _('就业成果记录')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['student', 'status']),
            models.Index(fields=['company_name']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f'{self.student.user.get_full_name()} - {self.company_name}'


class DuplicateCheckLog(models.Model):
    CHECK_TYPE = [
        ('AUTO', _('自动查重')),
        ('MANUAL', _('人工查重')),
    ]

    record = models.ForeignKey(EmploymentRecord, on_delete=models.CASCADE, related_name='duplicate_logs', verbose_name=_('就业记录'))
    check_type = models.CharField(_('查重类型'), max_length=10, choices=CHECK_TYPE, default='AUTO')
    checked_by = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='duplicate_checks', verbose_name=_('查重人'))
    duplicate_records = models.ManyToManyField(EmploymentRecord, related_name='duplicate_sources', verbose_name=_('疑似重复记录'))
    check_result = models.CharField(_('查重结果'), max_length=50, blank=True, null=True)
    similarity_score = models.FloatField(_('相似度分数'), blank=True, null=True)
    match_fields = models.JSONField(_('匹配字段'), default=dict, blank=True)
    is_duplicate = models.BooleanField(_('是否判定为重复'), default=False)
    operator_comment = models.TextField(_('操作人备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('查重时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('查重日志')
        verbose_name_plural = _('查重日志')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.record} - {self.get_check_type_display()}'


class EmploymentVerification(models.Model):
    record = models.OneToOneField(EmploymentRecord, on_delete=models.CASCADE, related_name='verification', verbose_name=_('就业记录'))
    verifier = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='employment_verifications', verbose_name=_('核实人'))
    verification_method = models.CharField(
        _('核实方式'),
        max_length=20,
        choices=[
            ('PHONE', _('电话核实')),
            ('EMAIL', _('邮件核实')),
            ('ONLINE', _('网络查询')),
            ('VISIT', _('上门核实')),
            ('OTHER', _('其他方式')),
        ],
        blank=True, null=True
    )
    verification_date = models.DateField(_('核实日期'), blank=True, null=True)
    verification_result = models.TextField(_('核实结果'), blank=True, null=True)
    contact_person = models.CharField(_('单位联系人'), max_length=50, blank=True, null=True)
    contact_position = models.CharField(_('联系人职位'), max_length=100, blank=True, null=True)
    contact_phone = models.CharField(_('联系电话'), max_length=20, blank=True, null=True)
    is_verified = models.BooleanField(_('核实通过'), default=False)
    attachment = models.FileField(_('核实附件'), upload_to='employment/verification/', blank=True, null=True)
    remark = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('就业核实记录')
        verbose_name_plural = _('就业核实记录')

    def __str__(self):
        return f'{self.record} - 核实记录'


class EmploymentArchive(models.Model):
    record = models.OneToOneField(EmploymentRecord, on_delete=models.CASCADE, related_name='archive', verbose_name=_('就业记录'))
    archive_number = models.CharField(_('档案编号'), max_length=50, unique=True)
    academic_year = models.CharField(_('毕业学年'), max_length=20)
    major = models.ForeignKey(Major, on_delete=models.SET_NULL, null=True, blank=True, related_name='employment_archives', verbose_name=_('专业'))
    grade = models.ForeignKey(Grade, on_delete=models.SET_NULL, null=True, blank=True, related_name='employment_archives', verbose_name=_('年级'))
    employment_type = models.CharField(_('就业类型'), max_length=20, choices=EmploymentType.choices)
    company_name = models.CharField(_('单位名称'), max_length=200)
    company_industry = models.CharField(_('所属行业'), max_length=100, blank=True, null=True)
    company_nature = models.CharField(_('单位性质'), max_length=50, blank=True, null=True)
    position = models.CharField(_('岗位名称'), max_length=100)
    salary = models.CharField(_('薪资待遇'), max_length=100, blank=True, null=True)
    work_location = models.CharField(_('工作地点'), max_length=200, blank=True, null=True)
    start_date = models.DateField(_('入职日期'), blank=True, null=True)
    is_verified = models.BooleanField(_('是否核实'), default=False)
    archived_by = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='archived_employment', verbose_name=_('入库人'))
    remark = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('就业档案')
        verbose_name_plural = _('就业档案')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['academic_year', 'major']),
            models.Index(fields=['company_name']),
        ]

    def __str__(self):
        return f'{self.archive_number} - {self.record.student.user.get_full_name()}'

    def save(self, *args, **kwargs):
        if not self.archive_number:
            from django.utils import timezone
            now = timezone.now()
            self.archive_number = f'EA{now.strftime("%Y%m%d%H%M%S")}'
        super().save(*args, **kwargs)


class EmploymentStatistics(models.Model):
    academic_year = models.CharField(_('统计学年'), max_length=20, unique=True)
    total_students = models.IntegerField(_('总学生数'), default=0)
    employed_count = models.IntegerField(_('已就业人数'), default=0)
    employment_rate = models.FloatField(_('就业率'), default=0.0)
    full_time_count = models.IntegerField(_('全职就业人数'), default=0)
    part_time_count = models.IntegerField(_('兼职就业人数'), default=0)
    entrepreneurship_count = models.IntegerField(_('自主创业人数'), default=0)
    further_study_count = models.IntegerField(_('升学人数'), default=0)
    abroad_count = models.IntegerField(_('出国深造人数'), default=0)
    government_count = models.IntegerField(_('公务员人数'), default=0)
    military_count = models.IntegerField(_('应征入伍人数'), default=0)
    other_count = models.IntegerField(_('其他就业人数'), default=0)
    average_salary = models.FloatField(_('平均薪资'), blank=True, null=True)
    median_salary = models.FloatField(_('薪资中位数'), blank=True, null=True)
    major_distribution = models.JSONField(_('专业分布'), default=dict, blank=True)
    industry_distribution = models.JSONField(_('行业分布'), default=dict, blank=True)
    region_distribution = models.JSONField(_('地区分布'), default=dict, blank=True)
    generated_at = models.DateTimeField(_('生成时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('就业统计')
        verbose_name_plural = _('就业统计')
        ordering = ['-academic_year']

    def __str__(self):
        return f'{self.academic_year} - 就业统计'
