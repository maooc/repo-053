from django.db import migrations, models
import django.db.models.deletion
from django.utils import timezone


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.CreateModel(
            name='UserAccount',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('password', models.CharField(max_length=128, verbose_name='password')),
                ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False, help_text='Designates that this user has all permissions without explicitly assigning them.', verbose_name='superuser status')),
                ('username', models.CharField(error_messages={'unique': 'A user with that username already exists.'}, help_text='Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.', max_length=150, unique=True, verbose_name='username')),
                ('first_name', models.CharField(blank=True, max_length=150, verbose_name='first name')),
                ('last_name', models.CharField(blank=True, max_length=150, verbose_name='last name')),
                ('email', models.EmailField(blank=True, max_length=254, verbose_name='email address')),
                ('is_staff', models.BooleanField(default=False, help_text='Designates whether the user can log into this admin site.', verbose_name='staff status')),
                ('is_active', models.BooleanField(default=True, help_text='Designates whether this user should be treated as active. Unselect this instead of deleting accounts.', verbose_name='active')),
                ('date_joined', models.DateTimeField(default=timezone.now, verbose_name='date joined')),
                ('role', models.CharField(choices=[('admin', '管理员'), ('finance', '财务人员'), ('project_manager', '项目负责人')], default='project_manager', max_length=20, verbose_name='角色')),
                ('phone', models.CharField(blank=True, max_length=20, null=True, verbose_name='联系电话')),
                ('department', models.CharField(blank=True, max_length=100, null=True, verbose_name='部门')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
                ('groups', models.ManyToManyField(blank=True, help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.', related_name='user_set', related_query_name='user', to='auth.Group', verbose_name='groups')),
                ('user_permissions', models.ManyToManyField(blank=True, help_text='Specific permissions for this user.', related_name='user_set', related_query_name='user', to='auth.Permission', verbose_name='user permissions')),
            ],
            options={
                'verbose_name': '用户账户',
                'verbose_name_plural': '用户账户',
                'db_table': 'user_account',
            },
        ),
        migrations.CreateModel(
            name='CharityProject',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, verbose_name='项目名称')),
                ('description', models.TextField(blank=True, null=True, verbose_name='项目描述')),
                ('target_amount', models.DecimalField(decimal_places=2, max_digits=15, verbose_name='目标金额')),
                ('start_date', models.DateField(verbose_name='开始日期')),
                ('end_date', models.DateField(blank=True, null=True, verbose_name='结束日期')),
                ('status', models.CharField(choices=[('active', '进行中'), ('completed', '已完成'), ('suspended', '已暂停')], default='active', max_length=20, verbose_name='状态')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='created_projects', to='core.useraccount', verbose_name='创建人')),
                ('project_manager', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='managed_projects', to='core.useraccount', verbose_name='项目负责人')),
            ],
            options={
                'verbose_name': '公益项目',
                'verbose_name_plural': '公益项目',
                'db_table': 'charity_project',
            },
        ),
        migrations.CreateModel(
            name='AuditLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action', models.CharField(choices=[('create', '创建'), ('update', '更新'), ('delete', '删除'), ('approve', '审批通过'), ('reject', '审批驳回'), ('pay', '付款'), ('report', '生成报告'), ('login', '登录')], max_length=20, verbose_name='操作类型')),
                ('model_name', models.CharField(choices=[('UserAccount', '用户账户'), ('CharityProject', '公益项目'), ('FundTransaction', '资金流水'), ('ExpenseRequest', '支出申请'), ('PublicReportSnapshot', '公开摘要')], max_length=50, verbose_name='操作模型')),
                ('object_id', models.BigIntegerField(verbose_name='对象ID')),
                ('object_repr', models.CharField(max_length=255, verbose_name='对象描述')),
                ('changes', models.JSONField(blank=True, null=True, verbose_name='变更内容')),
                ('ip_address', models.CharField(blank=True, max_length=50, null=True, verbose_name='IP地址')),
                ('user_agent', models.TextField(blank=True, null=True, verbose_name='用户代理')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='操作时间')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='audit_logs', to='core.useraccount', verbose_name='操作用户')),
            ],
            options={
                'verbose_name': '审计日志',
                'verbose_name_plural': '审计日志',
                'db_table': 'audit_log',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='ExpenseRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=200, verbose_name='申请标题')),
                ('amount', models.DecimalField(decimal_places=2, max_digits=15, verbose_name='申请金额')),
                ('beneficiary_info', models.TextField(verbose_name='受助说明')),
                ('description', models.TextField(blank=True, null=True, verbose_name='详细说明')),
                ('status', models.CharField(choices=[('pending', '待审核'), ('approved', '已通过'), ('rejected', '已驳回'), ('paid', '已付款')], default='pending', max_length=20, verbose_name='状态')),
                ('review_comment', models.TextField(blank=True, null=True, verbose_name='审核意见')),
                ('reviewed_at', models.DateTimeField(blank=True, null=True, verbose_name='审核时间')),
                ('paid_at', models.DateTimeField(blank=True, null=True, verbose_name='付款时间')),
                ('payment_reference', models.CharField(blank=True, max_length=100, null=True, verbose_name='付款参考号')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='created_expense_requests', to='core.useraccount', verbose_name='申请人')),
                ('paid_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='paid_expense_requests', to='core.useraccount', verbose_name='付款人')),
                ('project', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='expense_requests', to='core.charityproject', verbose_name='所属项目')),
                ('reviewed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='reviewed_expense_requests', to='core.useraccount', verbose_name='审核人')),
            ],
            options={
                'verbose_name': '支出申请',
                'verbose_name_plural': '支出申请',
                'db_table': 'expense_request',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='FundTransaction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('transaction_type', models.CharField(choices=[('income', '收入'), ('expense', '支出')], max_length=20, verbose_name='交易类型')),
                ('amount', models.DecimalField(decimal_places=2, max_digits=15, verbose_name='金额')),
                ('source_type', models.CharField(choices=[('donation', '捐赠收入'), ('refund', '退款'), ('grant', '政府拨款')], default='donation', max_length=30, verbose_name='来源类型')),
                ('donor_name', models.CharField(blank=True, max_length=100, null=True, verbose_name='捐赠人姓名')),
                ('donor_phone', models.CharField(blank=True, max_length=20, null=True, verbose_name='捐赠人电话')),
                ('transaction_reference', models.CharField(blank=True, max_length=100, null=True, verbose_name='交易参考号')),
                ('bank_reference', models.CharField(blank=True, max_length=100, null=True, verbose_name='银行参考号')),
                ('description', models.TextField(blank=True, null=True, verbose_name='交易描述')),
                ('is_valid', models.BooleanField(default=True, verbose_name='是否有效')),
                ('created_at', models.DateTimeField(default=timezone.now, verbose_name='创建时间')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='created_transactions', to='core.useraccount', verbose_name='创建人')),
                ('project', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='transactions', to='core.charityproject', verbose_name='所属项目')),
            ],
            options={
                'verbose_name': '资金流水',
                'verbose_name_plural': '资金流水',
                'db_table': 'fund_transaction',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='PublicReportSnapshot',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('snapshot_date', models.DateTimeField(default=timezone.now, verbose_name='快照日期')),
                ('project_name', models.CharField(max_length=200, verbose_name='项目名称')),
                ('project_description', models.TextField(blank=True, null=True, verbose_name='项目描述')),
                ('total_income', models.DecimalField(decimal_places=2, max_digits=15, verbose_name='总收入')),
                ('total_expense', models.DecimalField(decimal_places=2, max_digits=15, verbose_name='总支出')),
                ('balance', models.DecimalField(decimal_places=2, max_digits=15, verbose_name='当前余额')),
                ('recent_transactions', models.JSONField(blank=True, null=True, verbose_name='近期交易（脱敏）')),
                ('recent_expenses', models.JSONField(blank=True, null=True, verbose_name='近期支出（脱敏）')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='created_reports', to='core.useraccount', verbose_name='创建人')),
                ('project', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='report_snapshots', to='core.charityproject', verbose_name='所属项目')),
            ],
            options={
                'verbose_name': '公开摘要快照',
                'verbose_name_plural': '公开摘要快照',
                'db_table': 'public_report_snapshot',
                'ordering': ['-created_at'],
            },
        ),
    ]
