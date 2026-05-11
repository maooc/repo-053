from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from core.models import (
    UserAccount,
    CharityProject,
    FundTransaction,
    ExpenseRequest,
    PublicReportSnapshot,
    AuditLog,
)


@admin.register(UserAccount)
class UserAccountAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'is_active', 'is_staff']
    list_filter = ['role', 'is_active', 'is_staff']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering = ['-date_joined']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('扩展信息', {'fields': ('role', 'phone', 'department')}),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('扩展信息', {'fields': ('role', 'phone', 'department')}),
    )


@admin.register(CharityProject)
class CharityProjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'target_amount', 'start_date', 'end_date', 'status', 'project_manager', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['-created_at']
    readonly_fields = ['created_by', 'created_at', 'updated_at']
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(FundTransaction)
class FundTransactionAdmin(admin.ModelAdmin):
    list_display = ['project', 'transaction_type', 'amount', 'source_type', 'donor_name', 'created_at']
    list_filter = ['transaction_type', 'source_type', 'is_valid', 'created_at']
    search_fields = ['project__name', 'donor_name', 'transaction_reference']
    ordering = ['-created_at']
    readonly_fields = ['transaction_reference', 'created_by', 'created_at']
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(ExpenseRequest)
class ExpenseRequestAdmin(admin.ModelAdmin):
    list_display = ['title', 'project', 'amount', 'status', 'created_by', 'reviewed_by', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['title', 'project__name']
    ordering = ['-created_at']
    readonly_fields = ['created_by', 'reviewed_by', 'paid_by', 'created_at', 'updated_at', 'reviewed_at', 'paid_at', 'payment_reference']
    
    def get_readonly_fields(self, request, obj=None):
        readonly_fields = super().get_readonly_fields(request, obj)
        if obj and obj.status in ['approved', 'rejected', 'paid']:
            return list(readonly_fields) + ['project', 'title', 'amount', 'beneficiary_info', 'description', 'status', 'review_comment']
        return readonly_fields
    
    def has_delete_permission(self, request, obj=None):
        if obj is None:
            return True
        if obj.status in ['approved', 'paid']:
            return False
        return True
    
    def delete_model(self, request, obj):
        from core.models import AuditLog
        from core.utils import create_audit_log
        
        create_audit_log(
            user=request.user,
            action=AuditLog.ACTION_DELETE,
            model_name=AuditLog.MODEL_EXPENSE,
            object_id=obj.id,
            object_repr=str(obj),
            changes={'title': obj.title, 'amount': str(obj.amount), 'status': obj.status},
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT'),
        )
        super().delete_model(request, obj)


@admin.register(PublicReportSnapshot)
class PublicReportSnapshotAdmin(admin.ModelAdmin):
    list_display = ['project_name', 'total_income', 'total_expense', 'balance', 'created_by', 'created_at']
    list_filter = ['created_at']
    search_fields = ['project_name']
    ordering = ['-created_at']
    readonly_fields = ['created_by', 'created_at']
    
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'action', 'model_name', 'object_id', 'object_repr', 'ip_address', 'created_at']
    list_filter = ['action', 'model_name', 'created_at']
    search_fields = ['user__username', 'object_repr', 'ip_address']
    ordering = ['-created_at']
    readonly_fields = ['user', 'action', 'model_name', 'object_id', 'object_repr', 'changes', 'ip_address', 'user_agent', 'created_at']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False
