from django.db import models
from django.utils.translation import gettext_lazy as _
from users.models import StudentProfile, TeacherProfile, EnterpriseProfile, Major


class InternshipType(models.TextChoices):
    SUMMER = 'SUMMER', _('暑期实习')
    WINTER = 'WINTER', _('寒假实习')
    FULL_TIME = 'FULL_TIME', _('全职实习')
    PART_TIME = 'PART_TIME', _('兼职实习')


class InternshipStatus(models.TextChoices):
    DRAFT = 'DRAFT', _('草稿')
    PUBLISHED = 'PUBLISHED', _('已发布')
    CLOSED = 'CLOSED', _('已关闭')
    EXPIRED = 'EXPIRED', _('已过期')


class ApplicationStatus(models.TextChoices):
    SUBMITTED = 'SUBMITTED', _('已提交')
    REVIEWING = 'REVIEWING', _('审核中')
    INTERVIEW = 'INTERVIEW', _('待面试')
    ACCEPTED = 'ACCEPTED', _('已录用')
    REJECTED = 'REJECTED', _('已拒绝')
    WITHDRAWN = 'WITHDRAWN', _('已撤回')


class InternshipProgressStatus(models.TextChoices):
    NOT_STARTED = 'NOT_STARTED', _('未开始')
    IN_PROGRESS = 'IN_PROGRESS', _('进行中')
    PAUSED = 'PAUSED', _('暂停')
    COMPLETED = 'COMPLETED', _('已完成')
    TERMINATED = 'TERMINATED', _('已终止')


class ReportType(models.TextChoices):
    WEEKLY = 'WEEKLY', _('周报')
    MONTHLY = 'MONTHLY', _('月报')
    MIDTERM = 'MIDTERM', _('中期报告')
    FINAL = 'FINAL', _('最终报告')


class ReportStatus(models.TextChoices):
    DRAFT = 'DRAFT', _('草稿')
    SUBMITTED = 'SUBMITTED', _('已提交')
    REVIEWING = 'REVIEWING', _('审核中')
    APPROVED = 'APPROVED', _('已通过')
    NEEDS_REVISION = 'NEEDS_REVISION', _('需修改')
    REJECTED = 'REJECTED', _('已驳回')


class InternshipPosition(models.Model):
    enterprise = models.ForeignKey(EnterpriseProfile, on_delete=models.CASCADE, related_name='positions', verbose_name=_('企业'))
    title = models.CharField(_('岗位名称'), max_length=200)
    description = models.TextField(_('岗位描述'))
    requirements = models.TextField(_('岗位要求'))
    responsibilities = models.TextField(_('工作职责'), blank=True, null=True)
    internship_type = models.CharField(_('实习类型'), max_length=20, choices=InternshipType.choices)
    location = models.CharField(_('工作地点'), max_length=200)
    salary_range = models.CharField(_('薪资范围'), max_length=100, blank=True, null=True)
    subsidy_amount = models.DecimalField(_('补贴金额'), max_digits=10, decimal_places=2, default=0)
    positions_count = models.IntegerField(_('招聘人数'), default=1)
    application_deadline = models.DateField(_('申请截止日期'))
    start_date = models.DateField(_('实习开始日期'), blank=True, null=True)
    end_date = models.DateField(_('实习结束日期'), blank=True, null=True)
    duration_weeks = models.IntegerField(_('实习时长(周)'), blank=True, null=True)
    majors = models.ManyToManyField(Major, related_name='positions', verbose_name=_('对口专业'), blank=True)
    skills_required = models.TextField(_('所需技能'), blank=True, null=True)
    status = models.CharField(_('岗位状态'), max_length=20, choices=InternshipStatus.choices, default=InternshipStatus.DRAFT)
    is_approved = models.BooleanField(_('是否审核通过'), default=False)
    approved_by = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_positions', verbose_name=_('审核人'))
    approved_at = models.DateTimeField(_('审核时间'), blank=True, null=True)
    view_count = models.IntegerField(_('浏览次数'), default=0)
    match_score_weight = models.FloatField(_('匹配权重'), default=1.0)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('实习岗位')
        verbose_name_plural = _('实习岗位')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} - {self.enterprise.enterprise_name}'


class InternshipApplication(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='applications', verbose_name=_('学生'))
    position = models.ForeignKey(InternshipPosition, on_delete=models.CASCADE, related_name='applications', verbose_name=_('申请岗位'))
    resume = models.FileField(_('简历'), upload_to='resumes/', blank=True, null=True)
    cover_letter = models.TextField(_('自荐信'), blank=True, null=True)
    additional_info = models.TextField(_('附加信息'), blank=True, null=True)
    status = models.CharField(_('申请状态'), max_length=20, choices=ApplicationStatus.choices, default=ApplicationStatus.SUBMITTED)
    match_score = models.FloatField(_('匹配分数'), blank=True, null=True)
    match_reason = models.TextField(_('匹配原因'), blank=True, null=True)
    interview_time = models.DateTimeField(_('面试时间'), blank=True, null=True)
    interview_location = models.CharField(_('面试地点'), max_length=200, blank=True, null=True)
    interview_feedback = models.TextField(_('面试反馈'), blank=True, null=True)
    enterprise_comment = models.TextField(_('企业评语'), blank=True, null=True)
    school_comment = models.TextField(_('学校评语'), blank=True, null=True)
    handled_by = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='handled_applications', verbose_name=_('处理人'))
    handled_at = models.DateTimeField(_('处理时间'), blank=True, null=True)
    created_at = models.DateTimeField(_('申请时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('实习申请')
        verbose_name_plural = _('实习申请')
        ordering = ['-created_at']
        unique_together = ['student', 'position']

    def __str__(self):
        return f'{self.student.user.get_full_name()} - {self.position.title}'


class InternshipAgreement(models.Model):
    application = models.OneToOneField(InternshipApplication, on_delete=models.CASCADE, related_name='agreement', verbose_name=_('实习申请'))
    agreement_number = models.CharField(_('协议编号'), max_length=50, unique=True)
    student_sign_date = models.DateField(_('学生签字日期'), blank=True, null=True)
    enterprise_sign_date = models.DateField(_('企业签字日期'), blank=True, null=True)
    school_sign_date = models.DateField(_('学校签字日期'), blank=True, null=True)
    agreement_file = models.FileField(_('协议文件'), upload_to='agreements/', blank=True, null=True)
    is_signed = models.BooleanField(_('是否已签署'), default=False)
    start_date = models.DateField(_('实习开始日期'))
    end_date = models.DateField(_('实习结束日期'))
    work_content = models.TextField(_('工作内容'))
    subsidy_amount = models.DecimalField(_('补贴金额'), max_digits=10, decimal_places=2, default=0)
    payment_method = models.CharField(_('发放方式'), max_length=100, blank=True, null=True)
    mentor = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='mentored_agreements', verbose_name=_('指导教师'))
    enterprise_mentor = models.CharField(_('企业指导人'), max_length=100, blank=True, null=True)
    enterprise_mentor_contact = models.CharField(_('企业指导人联系方式'), max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('实习协议')
        verbose_name_plural = _('实习协议')

    def __str__(self):
        return self.agreement_number


class InternshipProgress(models.Model):
    agreement = models.OneToOneField(InternshipAgreement, on_delete=models.CASCADE, related_name='progress', verbose_name=_('实习协议'))
    status = models.CharField(_('实习状态'), max_length=20, choices=InternshipProgressStatus.choices, default=InternshipProgressStatus.NOT_STARTED)
    actual_start_date = models.DateField(_('实际开始日期'), blank=True, null=True)
    actual_end_date = models.DateField(_('实际结束日期'), blank=True, null=True)
    completed_weeks = models.IntegerField(_('已完成周数'), default=0)
    total_weeks = models.IntegerField(_('总周数'), default=0)
    attendance_rate = models.FloatField(_('出勤率'), blank=True, null=True)
    performance_score = models.FloatField(_('表现评分'), blank=True, null=True)
    mentor_comment = models.TextField(_('指导教师评语'), blank=True, null=True)
    enterprise_comment = models.TextField(_('企业评语'), blank=True, null=True)
    weekly_reports_submitted = models.IntegerField(_('已提交周报数'), default=0)
    weekly_reports_required = models.IntegerField(_('需提交周报数'), default=0)
    monthly_reports_submitted = models.IntegerField(_('已提交月报数'), default=0)
    monthly_reports_required = models.IntegerField(_('需提交月报数'), default=0)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('实习进度')
        verbose_name_plural = _('实习进度')

    def __str__(self):
        return f'{self.agreement.application.student.user.get_full_name()} - {self.get_status_display()}'


class InternshipReport(models.Model):
    progress = models.ForeignKey(InternshipProgress, on_delete=models.CASCADE, related_name='reports', verbose_name=_('实习进度'))
    report_type = models.CharField(_('报告类型'), max_length=20, choices=ReportType.choices)
    report_number = models.IntegerField(_('报告序号'), default=1)
    title = models.CharField(_('报告标题'), max_length=200)
    content = models.TextField(_('报告内容'))
    attachments = models.FileField(_('附件'), upload_to='reports/', blank=True, null=True)
    work_summary = models.TextField(_('工作小结'), blank=True, null=True)
    problems_encountered = models.TextField(_('遇到的问题'), blank=True, null=True)
    solutions = models.TextField(_('解决方案'), blank=True, null=True)
    next_plan = models.TextField(_('下一步计划'), blank=True, null=True)
    start_date = models.DateField(_('报告周期开始日期'), blank=True, null=True)
    end_date = models.DateField(_('报告周期结束日期'), blank=True, null=True)
    status = models.CharField(_('报告状态'), max_length=20, choices=ReportStatus.choices, default=ReportStatus.DRAFT)
    mentor_feedback = models.TextField(_('指导教师反馈'), blank=True, null=True)
    mentor_score = models.FloatField(_('指导教师评分'), blank=True, null=True)
    enterprise_feedback = models.TextField(_('企业反馈'), blank=True, null=True)
    enterprise_score = models.FloatField(_('企业评分'), blank=True, null=True)
    reviewed_by = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_reports', verbose_name=_('审核人'))
    reviewed_at = models.DateTimeField(_('审核时间'), blank=True, null=True)
    due_date = models.DateField(_('截止日期'), blank=True, null=True)
    is_late = models.BooleanField(_('是否迟交'), default=False)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('实习报告')
        verbose_name_plural = _('实习报告')
        ordering = ['-created_at']
        unique_together = ['progress', 'report_type', 'report_number']

    def __str__(self):
        return f'{self.get_report_type_display()} - {self.title}'


class DailyAttendance(models.Model):
    progress = models.ForeignKey(InternshipProgress, on_delete=models.CASCADE, related_name='attendances', verbose_name=_('实习进度'))
    date = models.DateField(_('日期'))
    check_in_time = models.TimeField(_('签到时间'), blank=True, null=True)
    check_out_time = models.TimeField(_('签退时间'), blank=True, null=True)
    status = models.CharField(
        _('考勤状态'),
        max_length=20,
        choices=[
            ('PRESENT', _('出勤')),
            ('LATE', _('迟到')),
            ('EARLY', _('早退')),
            ('ABSENT', _('缺勤')),
            ('LEAVE', _('请假')),
        ],
        default='PRESENT'
    )
    leave_type = models.CharField(
        _('请假类型'),
        max_length=20,
        choices=[
            ('SICK', _('病假')),
            ('PERSONAL', _('事假')),
            ('ANNUAL', _('年假')),
        ],
        blank=True, null=True
    )
    leave_approved = models.BooleanField(_('请假是否批准'), default=False)
    remark = models.TextField(_('备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('日常考勤')
        verbose_name_plural = _('日常考勤')
        ordering = ['-date']
        unique_together = ['progress', 'date']

    def __str__(self):
        return f'{self.progress.agreement.application.student.user.get_full_name()} - {self.date}'
