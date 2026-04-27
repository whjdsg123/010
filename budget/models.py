from django.db import models
from django.utils.translation import gettext_lazy as _
from users.models import Major, Grade, TeacherProfile, StudentProfile
from internships.models import InternshipAgreement, InternshipProgress


class SubsidyStandard(models.Model):
    name = models.CharField(_('标准名称'), max_length=100)
    description = models.TextField(_('标准描述'), blank=True, null=True)
    majors = models.ManyToManyField(Major, related_name='subsidy_standards', verbose_name=_('适用专业'), blank=True)
    grades = models.ManyToManyField(Grade, related_name='subsidy_standards', verbose_name=_('适用年级'), blank=True)
    daily_amount = models.DecimalField(_('每日补贴'), max_digits=10, decimal_places=2, default=0)
    weekly_amount = models.DecimalField(_('每周补贴'), max_digits=10, decimal_places=2, default=0)
    monthly_amount = models.DecimalField(_('每月补贴'), max_digits=10, decimal_places=2, default=0)
    total_max_amount = models.DecimalField(_('总补贴上限'), max_digits=10, decimal_places=2, default=0)
    max_days = models.IntegerField(_('最大补贴天数'), default=90)
    max_weeks = models.IntegerField(_('最大补贴周数'), default=12)
    max_months = models.IntegerField(_('最大补贴月数'), default=3)
    is_active = models.BooleanField(_('是否启用'), default=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('补贴标准')
        verbose_name_plural = _('补贴标准')
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class BudgetAllocation(models.Model):
    academic_year = models.CharField(_('学年'), max_length=20)
    major = models.ForeignKey(Major, on_delete=models.CASCADE, related_name='budget_allocations', verbose_name=_('专业'))
    total_budget = models.DecimalField(_('总预算'), max_digits=12, decimal_places=2)
    allocated_amount = models.DecimalField(_('已分配额度'), max_digits=12, decimal_places=2, default=0)
    frozen_amount = models.DecimalField(_('已冻结额度'), max_digits=12, decimal_places=2, default=0)
    paid_amount = models.DecimalField(_('已发放额度'), max_digits=12, decimal_places=2, default=0)
    remaining_amount = models.DecimalField(_('剩余额度'), max_digits=12, decimal_places=2, default=0)
    description = models.TextField(_('备注'), blank=True, null=True)
    approved_by = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_budgets', verbose_name=_('审批人'))
    is_approved = models.BooleanField(_('是否审批通过'), default=False)
    approved_at = models.DateTimeField(_('审批时间'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('预算分配')
        verbose_name_plural = _('预算分配')
        unique_together = ['academic_year', 'major']
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.academic_year} - {self.major.name}'

    def save(self, *args, **kwargs):
        self.remaining_amount = self.total_budget - self.allocated_amount - self.frozen_amount
        super().save(*args, **kwargs)


class SubsidyFrozen(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='frozen_subsidies', verbose_name=_('学生'))
    agreement = models.OneToOneField(InternshipAgreement, on_delete=models.CASCADE, related_name='frozen_subsidy', verbose_name=_('实习协议'))
    standard = models.ForeignKey(SubsidyStandard, on_delete=models.SET_NULL, null=True, blank=True, related_name='frozen_records', verbose_name=_('补贴标准'))
    budget_allocation = models.ForeignKey(BudgetAllocation, on_delete=models.SET_NULL, null=True, blank=True, related_name='frozen_records', verbose_name=_('预算分配'))
    daily_amount = models.DecimalField(_('每日补贴'), max_digits=10, decimal_places=2, default=0)
    expected_days = models.IntegerField(_('预计天数'), default=0)
    frozen_amount = models.DecimalField(_('冻结额度'), max_digits=10, decimal_places=2)
    used_amount = models.DecimalField(_('已使用额度'), max_digits=10, decimal_places=2, default=0)
    remaining_amount = models.DecimalField(_('剩余额度'), max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField(_('是否有效'), default=True)
    released_at = models.DateTimeField(_('释放时间'), blank=True, null=True)
    release_reason = models.CharField(_('释放原因'), max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('补贴冻结记录')
        verbose_name_plural = _('补贴冻结记录')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student.user.get_full_name()} - {self.frozen_amount}'

    def save(self, *args, **kwargs):
        self.remaining_amount = self.frozen_amount - self.used_amount
        super().save(*args, **kwargs)


class ReimbursementApplication(models.Model):
    REIMBURSEMENT_STATUS = [
        ('DRAFT', _('草稿')),
        ('SUBMITTED', _('已提交')),
        ('REVIEWING', _('审核中')),
        ('APPROVED', _('已批准')),
        ('PAID', _('已发放')),
        ('REJECTED', _('已驳回')),
    ]

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='reimbursements', verbose_name=_('学生'))
    frozen_subsidy = models.ForeignKey(SubsidyFrozen, on_delete=models.CASCADE, related_name='reimbursements', verbose_name=_('冻结补贴'))
    progress = models.ForeignKey(InternshipProgress, on_delete=models.CASCADE, related_name='reimbursements', verbose_name=_('实习进度'))
    application_number = models.CharField(_('申请编号'), max_length=50, unique=True)
    title = models.CharField(_('申请标题'), max_length=200)
    start_date = models.DateField(_('补贴开始日期'))
    end_date = models.DateField(_('补贴结束日期'))
    days_count = models.IntegerField(_('天数'))
    daily_amount = models.DecimalField(_('每日补贴'), max_digits=10, decimal_places=2)
    requested_amount = models.DecimalField(_('申请金额'), max_digits=10, decimal_places=2)
    attachment = models.FileField(_('附件证明'), upload_to='reimbursements/', blank=True, null=True)
    remark = models.TextField(_('备注'), blank=True, null=True)
    status = models.CharField(_('申请状态'), max_length=20, choices=REIMBURSEMENT_STATUS, default='DRAFT')
    reviewer = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_reimbursements', verbose_name=_('审核人'))
    review_comment = models.TextField(_('审核意见'), blank=True, null=True)
    reviewed_at = models.DateTimeField(_('审核时间'), blank=True, null=True)
    paid_at = models.DateTimeField(_('发放时间'), blank=True, null=True)
    paid_amount = models.DecimalField(_('实际发放金额'), max_digits=10, decimal_places=2, blank=True, null=True)
    payment_method = models.CharField(_('发放方式'), max_length=100, blank=True, null=True)
    transaction_id = models.CharField(_('交易单号'), max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('报销申请')
        verbose_name_plural = _('报销申请')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.application_number} - {self.title}'

    def save(self, *args, **kwargs):
        if not self.application_number:
            from django.utils import timezone
            self.application_number = f'RA{timezone.now().strftime("%Y%m%d%H%M%S")}'
        super().save(*args, **kwargs)


class PaymentRecord(models.Model):
    PAYMENT_TYPE = [
        ('SUBSIDY', _('实习补贴')),
        ('ALLOWANCE', _('生活补助')),
        ('TRANSPORT', _('交通补贴')),
        ('MEAL', _('餐饮补贴')),
        ('OTHER', _('其他')),
    ]

    PAYMENT_STATUS = [
        ('PENDING', _('待发放')),
        ('PROCESSING', _('处理中')),
        ('SUCCESS', _('已成功')),
        ('FAILED', _('失败')),
        ('REFUNDED', _('已退回')),
    ]

    reimbursement = models.ForeignKey(ReimbursementApplication, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments', verbose_name=_('报销申请'))
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='payment_records', verbose_name=_('学生'))
    payment_type = models.CharField(_('支付类型'), max_length=20, choices=PAYMENT_TYPE, default='SUBSIDY')
    amount = models.DecimalField(_('支付金额'), max_digits=10, decimal_places=2)
    status = models.CharField(_('支付状态'), max_length=20, choices=PAYMENT_STATUS, default='PENDING')
    payment_method = models.CharField(_('支付方式'), max_length=50, blank=True, null=True)
    transaction_id = models.CharField(_('交易单号'), max_length=100, blank=True, null=True)
    bank_account = models.CharField(_('银行账号'), max_length=50, blank=True, null=True)
    bank_name = models.CharField(_('开户银行'), max_length=100, blank=True, null=True)
    recipient_name = models.CharField(_('收款人姓名'), max_length=50, blank=True, null=True)
    description = models.TextField(_('支付说明'), blank=True, null=True)
    initiated_at = models.DateTimeField(_('发起时间'), blank=True, null=True)
    completed_at = models.DateTimeField(_('完成时间'), blank=True, null=True)
    failed_reason = models.TextField(_('失败原因'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('支付记录')
        verbose_name_plural = _('支付记录')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student.user.get_full_name()} - {self.amount} ({self.get_status_display()})'


class BudgetTransaction(models.Model):
    TRANSACTION_TYPE = [
        ('ALLOCATION', _('预算分配')),
        ('ADJUSTMENT', _('预算调整')),
        ('FREEZE', _('额度冻结')),
        ('RELEASE', _('额度释放')),
        ('PAYMENT', _('实际支付')),
        ('REFUND', _('退款')),
    ]

    budget_allocation = models.ForeignKey(BudgetAllocation, on_delete=models.CASCADE, related_name='transactions', verbose_name=_('预算分配'))
    transaction_type = models.CharField(_('交易类型'), max_length=20, choices=TRANSACTION_TYPE)
    amount = models.DecimalField(_('交易金额'), max_digits=12, decimal_places=2)
    previous_allocated = models.DecimalField(_('变更前已分配'), max_digits=12, decimal_places=2, default=0)
    previous_frozen = models.DecimalField(_('变更前已冻结'), max_digits=12, decimal_places=2, default=0)
    previous_paid = models.DecimalField(_('变更前已支付'), max_digits=12, decimal_places=2, default=0)
    new_allocated = models.DecimalField(_('变更后已分配'), max_digits=12, decimal_places=2, default=0)
    new_frozen = models.DecimalField(_('变更后已冻结'), max_digits=12, decimal_places=2, default=0)
    new_paid = models.DecimalField(_('变更后已支付'), max_digits=12, decimal_places=2, default=0)
    reference_id = models.IntegerField(_('关联ID'), blank=True, null=True)
    reference_type = models.CharField(_('关联类型'), max_length=50, blank=True, null=True)
    description = models.TextField(_('交易说明'), blank=True, null=True)
    operator = models.ForeignKey(TeacherProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='budget_transactions', verbose_name=_('操作人'))
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('预算交易记录')
        verbose_name_plural = _('预算交易记录')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_transaction_type_display()} - {self.amount}'
