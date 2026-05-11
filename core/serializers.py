from django.db.models import Sum
from rest_framework import serializers
from django.contrib.auth import get_user_model

from core.models import (
    UserAccount,
    CharityProject,
    FundTransaction,
    ExpenseRequest,
    PublicReportSnapshot,
    AuditLog,
)
from core.utils import mask_name, mask_beneficiary_info

User = get_user_model()


class UserAccountSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    
    class Meta:
        model = UserAccount
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 
                  'role', 'role_display', 'phone', 'department', 
                  'created_at', 'updated_at', 'is_active']
        read_only_fields = ['created_at', 'updated_at']


class UserLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class CharityProjectSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    project_manager_name = serializers.CharField(source='project_manager.get_full_name', read_only=True)
    balance = serializers.SerializerMethodField()
    
    class Meta:
        model = CharityProject
        fields = ['id', 'name', 'description', 'target_amount', 'start_date', 
                  'end_date', 'status', 'status_display', 'created_by', 
                  'created_by_name', 'project_manager', 'project_manager_name',
                  'created_at', 'updated_at', 'balance']
        read_only_fields = ['created_at', 'updated_at', 'created_by']
    
    def get_balance(self, obj):
        return obj.get_balance()


class CharityProjectCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CharityProject
        fields = ['name', 'description', 'target_amount', 'start_date', 
                  'end_date', 'status', 'project_manager']


class FundTransactionSerializer(serializers.ModelSerializer):
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)
    source_type_display = serializers.CharField(source='get_source_type_display', read_only=True)
    project_name = serializers.CharField(source='project.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = FundTransaction
        fields = ['id', 'project', 'project_name', 'transaction_type', 
                  'transaction_type_display', 'amount', 'source_type', 
                  'source_type_display', 'donor_name', 'donor_phone',
                  'transaction_reference', 'bank_reference', 'description',
                  'is_valid', 'created_by', 'created_by_name', 'created_at']
        read_only_fields = ['created_at', 'transaction_reference', 'is_valid', 'created_by']


class FundTransactionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = FundTransaction
        fields = ['project', 'amount', 'source_type', 'donor_name', 
                  'donor_phone', 'bank_reference', 'description']


class ExpenseRequestSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    project_name = serializers.CharField(source='project.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    reviewed_by_name = serializers.CharField(source='reviewed_by.get_full_name', read_only=True, default=None)
    paid_by_name = serializers.CharField(source='paid_by.get_full_name', read_only=True, default=None)
    
    class Meta:
        model = ExpenseRequest
        fields = ['id', 'project', 'project_name', 'title', 'amount', 
                  'beneficiary_info', 'description', 'status', 'status_display',
                  'created_by', 'created_by_name', 'reviewed_by', 'reviewed_by_name',
                  'review_comment', 'reviewed_at', 'paid_by', 'paid_by_name',
                  'paid_at', 'payment_reference', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at', 'created_by', 'status',
                           'reviewed_by', 'reviewed_at', 'paid_by', 'paid_at',
                           'payment_reference']


class ExpenseRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseRequest
        fields = ['project', 'title', 'amount', 'beneficiary_info', 'description']


class ExpenseRequestReviewSerializer(serializers.Serializer):
    comment = serializers.CharField(required=False, allow_blank=True)


class PublicReportSnapshotSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source='project.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = PublicReportSnapshot
        fields = ['id', 'project', 'project_name', 'snapshot_date', 
                  'project_name', 'project_description', 'total_income', 
                  'total_expense', 'balance', 'recent_transactions', 
                  'recent_expenses', 'created_by', 'created_by_name', 'created_at']
        read_only_fields = ['created_at']


class PublicReportGenerateSerializer(serializers.Serializer):
    project_id = serializers.IntegerField()


class PublicReportDetailSerializer(serializers.ModelSerializer):
    recent_transactions = serializers.SerializerMethodField()
    recent_expenses = serializers.SerializerMethodField()
    
    class Meta:
        model = PublicReportSnapshot
        fields = ['id', 'project_name', 'snapshot_date', 'project_description',
                  'total_income', 'total_expense', 'balance', 
                  'recent_transactions', 'recent_expenses', 'created_at']
    
    def get_recent_transactions(self, obj):
        if not obj.recent_transactions:
            return []
        return [
            {
                'transaction_type': t.get('transaction_type'),
                'amount': t.get('amount'),
                'donor_name_masked': mask_name(t.get('donor_name', '')) if t.get('donor_name') else None,
                'created_at': t.get('created_at'),
            }
            for t in obj.recent_transactions
        ]
    
    def get_recent_expenses(self, obj):
        if not obj.recent_expenses:
            return []
        return [
            {
                'title': e.get('title'),
                'amount': e.get('amount'),
                'beneficiary_info_masked': mask_beneficiary_info(e.get('beneficiary_info', '')),
                'status': e.get('status'),
                'created_at': e.get('created_at'),
            }
            for e in obj.recent_expenses
        ]


class AuditLogSerializer(serializers.ModelSerializer):
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    model_name_display = serializers.CharField(source='get_model_name_display', read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = AuditLog
        fields = ['id', 'user', 'user_name', 'action', 'action_display',
                  'model_name', 'model_name_display', 'object_id', 'object_repr',
                  'changes', 'ip_address', 'user_agent', 'created_at']
        read_only_fields = ['created_at']
