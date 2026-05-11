from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from decimal import Decimal

from core.models import (
    UserAccount, 
    CharityProject, 
    FundTransaction, 
    ExpenseRequest, 
    PublicReportSnapshot,
    AuditLog
)


class PublicReportGenerateTest(APITestCase):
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
        
        self.project = CharityProject.objects.create(
            name='测试公益项目',
            description='这是一个测试项目',
            target_amount=Decimal('100000.00'),
            start_date=timezone.now().date(),
            status=CharityProject.STATUS_ACTIVE,
            created_by=self.admin_user,
            project_manager=self.project_manager
        )
        
        self.generate_url = reverse('generate-report')
    
    def test_generate_public_report_success_as_admin(self):
        self.client.force_authenticate(user=self.admin_user)
        
        FundTransaction.objects.create(
            project=self.project,
            transaction_type=FundTransaction.TYPE_INCOME,
            amount=Decimal('5000.00'),
            donor_name='张三',
            donor_phone='13800138000',
            is_valid=True,
            created_by=self.finance_user
        )
        FundTransaction.objects.create(
            project=self.project,
            transaction_type=FundTransaction.TYPE_INCOME,
            amount=Decimal('3000.00'),
            donor_name='李四',
            is_valid=True,
            created_by=self.finance_user
        )
        
        ExpenseRequest.objects.create(
            project=self.project,
            title='测试支出申请',
            amount=Decimal('2000.00'),
            beneficiary_info='受益人：王五，身份证号：110101199001011234，家庭住址：北京市朝阳区某某街道123号，患有白血病需要治疗',
            status=ExpenseRequest.STATUS_APPROVED,
            created_by=self.project_manager,
            reviewed_by=self.admin_user
        )
        
        response = self.client.post(self.generate_url, {'project_id': self.project.id}, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        report = PublicReportSnapshot.objects.get(project=self.project)
        self.assertEqual(report.project_name, '测试公益项目')
        self.assertEqual(report.total_income, Decimal('8000.00'))
        self.assertEqual(report.total_expense, Decimal('0.00'))
        self.assertEqual(report.balance, Decimal('8000.00'))
        
        self.assertEqual(len(report.recent_transactions), 2)
        
        self.assertEqual(AuditLog.objects.filter(
            action=AuditLog.ACTION_REPORT,
            model_name=AuditLog.MODEL_REPORT,
            object_id=report.id
        ).count(), 1)
        
        self.assertIn('id', response.data)
        self.assertIn('project_name', response.data)
        self.assertIn('recent_transactions', response.data)
        self.assertIn('recent_expenses', response.data)
    
    def test_generate_public_report_success_as_finance(self):
        self.client.force_authenticate(user=self.finance_user)
        
        response = self.client.post(self.generate_url, {'project_id': self.project.id}, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(PublicReportSnapshot.objects.filter(project=self.project).exists())
    
    def test_generate_public_report_project_not_found(self):
        self.client.force_authenticate(user=self.admin_user)
        
        non_existent_id = 999999
        response = self.client.post(self.generate_url, {'project_id': non_existent_id}, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error'], '项目不存在')
        
        self.assertEqual(PublicReportSnapshot.objects.count(), 0)
    
    def test_generate_public_report_permission_denied_project_manager(self):
        self.client.force_authenticate(user=self.project_manager)
        
        response = self.client.post(self.generate_url, {'project_id': self.project.id}, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(PublicReportSnapshot.objects.count(), 0)
    
    def test_generate_public_report_permission_denied_unauthenticated(self):
        response = self.client.post(self.generate_url, {'project_id': self.project.id}, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(PublicReportSnapshot.objects.count(), 0)
