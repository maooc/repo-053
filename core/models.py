from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class UserAccount(AbstractUser):
    ROLE_ADMIN = 'admin'
    ROLE_FINANCE = 'finance'
    ROLE_PROJECT_MANAGER = 'project_manager'
    
    ROLE_CHOICES = [
        (ROLE_ADMIN, '管理员'),
        (ROLE_FINANCE, '财务人员'),
        (ROLE_PROJECT_MANAGER, '项目负责人'),
    ]
    
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_PROJECT_MANAGER,
        verbose_name='角色'
    )
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='联系电话')
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name='部门')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '用户账户'
        verbose_name_plural = '用户账户'
        db_table = 'user_account'
    
    def __str__(self):
        return f"{self.username} - {self.get_role_display()}"


class CharityProject(models.Model):
    STATUS_ACTIVE = 'active'
    STATUS_COMPLETED = 'completed'
    STATUS_SUSPENDED = 'suspended'
    
    STATUS_CHOICES = [
        (STATUS_ACTIVE, '进行中'),
        (STATUS_COMPLETED, '已完成'),
        (STATUS_SUSPENDED, '已暂停'),
    ]
    
    name = models.CharField(max_length=200, verbose_name='项目名称')
    description = models.TextField(blank=True, null=True, verbose_name='项目描述')
    target_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='目标金额')
    start_date = models.DateField(verbose_name='开始日期')
    end_date = models.DateField(blank=True, null=True, verbose_name='结束日期')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
        verbose_name='状态'
    )
    created_by = models.ForeignKey(
        UserAccount,
        on_delete=models.PROTECT,
        related_name='created_projects',
        verbose_name='创建人'
    )
    project_manager = models.ForeignKey(
        UserAccount,
        on_delete=models.PROTECT,
        related_name='managed_projects',
        verbose_name='项目负责人'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '公益项目'
        verbose_name_plural = '公益项目'
        db_table = 'charity_project'
    
    def __str__(self):
        return self.name
    
    def get_balance(self):
        from django.db.models import Sum
        
        transactions = FundTransaction.objects.filter(project=self, is_valid=True)
        income = transactions.filter(transaction_type=FundTransaction.TYPE_INCOME).aggregate(
            total=Sum('amount')
        )['total'] or 0
        expense = transactions.filter(transaction_type=FundTransaction.TYPE_EXPENSE).aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        return income - expense


class FundTransaction(models.Model):
    TYPE_INCOME = 'income'
    TYPE_EXPENSE = 'expense'
    
    TYPE_CHOICES = [
        (TYPE_INCOME, '收入'),
        (TYPE_EXPENSE, '支出'),
    ]
    
    SOURCE_DONATION = 'donation'
    SOURCE_REFUND = 'refund'
    SOURCE_GRANT = 'grant'
    
    SOURCE_CHOICES = [
        (SOURCE_DONATION, '捐赠收入'),
        (SOURCE_REFUND, '退款'),
        (SOURCE_GRANT, '政府拨款'),
    ]
    
    project = models.ForeignKey(
        CharityProject,
        on_delete=models.PROTECT,
        related_name='transactions',
        verbose_name='所属项目'
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        verbose_name='交易类型'
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='金额')
    source_type = models.CharField(
        max_length=30,
        choices=SOURCE_CHOICES,
        default=SOURCE_DONATION,
        verbose_name='来源类型'
    )
    donor_name = models.CharField(max_length=100, blank=True, null=True, verbose_name='捐赠人姓名')
    donor_phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='捐赠人电话')
    transaction_reference = models.CharField(max_length=100, blank=True, null=True, verbose_name='交易参考号')
    bank_reference = models.CharField(max_length=100, blank=True, null=True, verbose_name='银行参考号')
    description = models.TextField(blank=True, null=True, verbose_name='交易描述')
    is_valid = models.BooleanField(default=True, verbose_name='是否有效')
    created_by = models.ForeignKey(
        UserAccount,
        on_delete=models.PROTECT,
        related_name='created_transactions',
        verbose_name='创建人'
    )
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '资金流水'
        verbose_name_plural = '资金流水'
        db_table = 'fund_transaction'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_transaction_type_display()} - {self.amount} - {self.project.name}"


class ExpenseRequest(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_PAID = 'paid'
    
    STATUS_CHOICES = [
        (STATUS_PENDING, '待审核'),
        (STATUS_APPROVED, '已通过'),
        (STATUS_REJECTED, '已驳回'),
        (STATUS_PAID, '已付款'),
    ]
    
    project = models.ForeignKey(
        CharityProject,
        on_delete=models.PROTECT,
        related_name='expense_requests',
        verbose_name='所属项目'
    )
    title = models.CharField(max_length=200, verbose_name='申请标题')
    amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='申请金额')
    beneficiary_info = models.TextField(verbose_name='受助说明')
    description = models.TextField(blank=True, null=True, verbose_name='详细说明')
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        verbose_name='状态'
    )
    created_by = models.ForeignKey(
        UserAccount,
        on_delete=models.PROTECT,
        related_name='created_expense_requests',
        verbose_name='申请人'
    )
    reviewed_by = models.ForeignKey(
        UserAccount,
        on_delete=models.PROTECT,
        related_name='reviewed_expense_requests',
        blank=True,
        null=True,
        verbose_name='审核人'
    )
    review_comment = models.TextField(blank=True, null=True, verbose_name='审核意见')
    reviewed_at = models.DateTimeField(blank=True, null=True, verbose_name='审核时间')
    paid_by = models.ForeignKey(
        UserAccount,
        on_delete=models.PROTECT,
        related_name='paid_expense_requests',
        blank=True,
        null=True,
        verbose_name='付款人'
    )
    paid_at = models.DateTimeField(blank=True, null=True, verbose_name='付款时间')
    payment_reference = models.CharField(max_length=100, blank=True, null=True, verbose_name='付款参考号')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        verbose_name = '支出申请'
        verbose_name_plural = '支出申请'
        db_table = 'expense_request'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.amount} - {self.get_status_display()}"


class PublicReportSnapshot(models.Model):
    project = models.ForeignKey(
        CharityProject,
        on_delete=models.PROTECT,
        related_name='report_snapshots',
        verbose_name='所属项目'
    )
    snapshot_date = models.DateTimeField(default=timezone.now, verbose_name='快照日期')
    project_name = models.CharField(max_length=200, verbose_name='项目名称')
    project_description = models.TextField(blank=True, null=True, verbose_name='项目描述')
    total_income = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='总收入')
    total_expense = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='总支出')
    balance = models.DecimalField(max_digits=15, decimal_places=2, verbose_name='当前余额')
    recent_transactions = models.JSONField(blank=True, null=True, verbose_name='近期交易（脱敏）')
    recent_expenses = models.JSONField(blank=True, null=True, verbose_name='近期支出（脱敏）')
    created_by = models.ForeignKey(
        UserAccount,
        on_delete=models.PROTECT,
        related_name='created_reports',
        verbose_name='创建人'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        verbose_name = '公开摘要快照'
        verbose_name_plural = '公开摘要快照'
        db_table = 'public_report_snapshot'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.project_name} - {self.snapshot_date.strftime('%Y-%m-%d %H:%M')}"


class AuditLog(models.Model):
    ACTION_CREATE = 'create'
    ACTION_UPDATE = 'update'
    ACTION_DELETE = 'delete'
    ACTION_APPROVE = 'approve'
    ACTION_REJECT = 'reject'
    ACTION_PAY = 'pay'
    ACTION_REPORT = 'report'
    ACTION_LOGIN = 'login'
    
    ACTION_CHOICES = [
        (ACTION_CREATE, '创建'),
        (ACTION_UPDATE, '更新'),
        (ACTION_DELETE, '删除'),
        (ACTION_APPROVE, '审批通过'),
        (ACTION_REJECT, '审批驳回'),
        (ACTION_PAY, '付款'),
        (ACTION_REPORT, '生成报告'),
        (ACTION_LOGIN, '登录'),
    ]
    
    MODEL_USER = 'UserAccount'
    MODEL_PROJECT = 'CharityProject'
    MODEL_TRANSACTION = 'FundTransaction'
    MODEL_EXPENSE = 'ExpenseRequest'
    MODEL_REPORT = 'PublicReportSnapshot'
    
    MODEL_CHOICES = [
        (MODEL_USER, '用户账户'),
        (MODEL_PROJECT, '公益项目'),
        (MODEL_TRANSACTION, '资金流水'),
        (MODEL_EXPENSE, '支出申请'),
        (MODEL_REPORT, '公开摘要'),
    ]
    
    user = models.ForeignKey(
        UserAccount,
        on_delete=models.PROTECT,
        related_name='audit_logs',
        verbose_name='操作用户'
    )
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name='操作类型'
    )
    model_name = models.CharField(
        max_length=50,
        choices=MODEL_CHOICES,
        verbose_name='操作模型'
    )
    object_id = models.BigIntegerField(verbose_name='对象ID')
    object_repr = models.CharField(max_length=255, verbose_name='对象描述')
    changes = models.JSONField(blank=True, null=True, verbose_name='变更内容')
    ip_address = models.CharField(max_length=50, blank=True, null=True, verbose_name='IP地址')
    user_agent = models.TextField(blank=True, null=True, verbose_name='用户代理')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='操作时间')
    
    class Meta:
        verbose_name = '审计日志'
        verbose_name_plural = '审计日志'
        db_table = 'audit_log'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user} - {self.get_action_display()} - {self.object_repr}"
