from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from decimal import Decimal

from core.models import (
    UserAccount, 
    AuditLog
)


class AuditLogPermissionTest(APITestCase):
    def setUp(self):
        self.admin_user = UserAccount.objects.create_user(
            username='admin',
            password='admin123',
            role=UserAccount.ROLE_ADMIN
        )
        self.finance_user = UserAccount.objects.create_user(
            username='finance',
            password='finance123',
            role=UserAccount.ROLE_FINANCE
        )
        self.project_manager = UserAccount.objects.create_user(
            username='pm',
            password='pm123',
            role=UserAccount.ROLE_PROJECT_MANAGER
        )
        
        self.audit_log = AuditLog.objects.create(
            user=self.admin_user,
            action=AuditLog.ACTION_CREATE,
            model_name=AuditLog.MODEL_PROJECT,
            object_id=1,
            object_repr='测试项目',
            changes={'name': '测试项目'}
        )
        
        self.list_url = reverse('audit-log-list')
        self.detail_url = reverse('audit-log-detail', kwargs={'pk': self.audit_log.id})
    
    def test_admin_can_list_audit_logs(self):
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get(self.list_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_admin_can_retrieve_audit_log_detail(self):
        self.client.force_authenticate(user=self.admin_user)
        
        response = self.client.get(self.detail_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], self.audit_log.id)
    
    def test_finance_cannot_list_audit_logs(self):
        self.client.force_authenticate(user=self.finance_user)
        
        response = self.client.get(self.list_url)
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_finance_cannot_retrieve_audit_log_detail(self):
        self.client.force_authenticate(user=self.finance_user)
        
        response = self.client.get(self.detail_url)
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_project_manager_cannot_list_audit_logs(self):
        self.client.force_authenticate(user=self.project_manager)
        
        response = self.client.get(self.list_url)
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_unauthenticated_cannot_list_audit_logs(self):
        response = self.client.get(self.list_url)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_audit_log_filter_by_user_id(self):
        self.client.force_authenticate(user=self.admin_user)
        
        AuditLog.objects.create(
            user=self.finance_user,
            action=AuditLog.ACTION_UPDATE,
            model_name=AuditLog.MODEL_TRANSACTION,
            object_id=2,
            object_repr='交易更新'
        )
        
        response = self.client.get(self.list_url, {'user_id': self.finance_user.id})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['user'], self.finance_user.id)
    
    def test_audit_log_filter_by_model_name(self):
        self.client.force_authenticate(user=self.admin_user)
        
        AuditLog.objects.create(
            user=self.admin_user,
            action=AuditLog.ACTION_UPDATE,
            model_name=AuditLog.MODEL_TRANSACTION,
            object_id=2,
            object_repr='交易更新'
        )
        
        response = self.client.get(self.list_url, {'model_name': AuditLog.MODEL_TRANSACTION})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['model_name'], AuditLog.MODEL_TRANSACTION)
    
    def test_audit_log_filter_by_action(self):
        self.client.force_authenticate(user=self.admin_user)
        
        AuditLog.objects.create(
            user=self.admin_user,
            action=AuditLog.ACTION_UPDATE,
            model_name=AuditLog.MODEL_PROJECT,
            object_id=2,
            object_repr='项目更新'
        )
        
        response = self.client.get(self.list_url, {'action': AuditLog.ACTION_CREATE})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['action'], AuditLog.ACTION_CREATE)
