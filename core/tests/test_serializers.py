from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from decimal import Decimal

from core.models import (
    UserAccount, 
    CharityProject, 
    PublicReportSnapshot,
)
from core.serializers import PublicReportDetailSerializer
from core.utils import mask_name, mask_beneficiary_info


class PublicReportSerializerMaskingTest(TestCase):
    def setUp(self):
        self.admin_user = UserAccount.objects.create_user(
            username='admin',
            password='admin123',
            role=UserAccount.ROLE_ADMIN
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
    
    def test_serializer_masked_donor_name_structure(self):
        report = PublicReportSnapshot.objects.create(
            project=self.project,
            snapshot_date=timezone.now(),
            project_name='测试公益项目',
            project_description='测试描述',
            total_income=Decimal('10000.00'),
            total_expense=Decimal('2000.00'),
            balance=Decimal('8000.00'),
            recent_transactions=[
                {
                    'transaction_type': 'income',
                    'amount': '5000.00',
                    'donor_name': '张三',
                    'created_at': '2024-01-15T10:00:00'
                },
                {
                    'transaction_type': 'income',
                    'amount': '3000.00',
                    'donor_name': '张三丰',
                    'created_at': '2024-01-14T09:00:00'
                },
                {
                    'transaction_type': 'income',
                    'amount': '2000.00',
                    'donor_name': None,
                    'created_at': '2024-01-13T08:00:00'
                }
            ],
            recent_expenses=[],
            created_by=self.admin_user
        )
        
        serializer = PublicReportDetailSerializer(report)
        data = serializer.data
        
        self.assertIn('recent_transactions', data)
        self.assertEqual(len(data['recent_transactions']), 3)
        
        for tx in data['recent_transactions']:
            self.assertIn('transaction_type', tx)
            self.assertIn('amount', tx)
            self.assertIn('donor_name_masked', tx)
            self.assertIn('created_at', tx)
            self.assertNotIn('donor_name', tx)
        
        self.assertEqual(data['recent_transactions'][0]['donor_name_masked'], '张*')
        self.assertEqual(data['recent_transactions'][1]['donor_name_masked'], '张*丰')
        self.assertIsNone(data['recent_transactions'][2]['donor_name_masked'])
    
    def test_serializer_masked_beneficiary_info_structure(self):
        report = PublicReportSnapshot.objects.create(
            project=self.project,
            snapshot_date=timezone.now(),
            project_name='测试公益项目',
            project_description='测试描述',
            total_income=Decimal('10000.00'),
            total_expense=Decimal('2000.00'),
            balance=Decimal('8000.00'),
            recent_transactions=[],
            recent_expenses=[
                {
                    'title': '病种信息测试',
                    'amount': '5000.00',
                    'beneficiary_info': '受益人患有白血病需要治疗',
                    'status': 'approved',
                    'created_at': '2024-01-15T10:00:00'
                },
                {
                    'title': '银行账户测试',
                    'amount': '3000.00',
                    'beneficiary_info': '帮助贫困学生支付学费，银行账户：6222021234567890',
                    'status': 'paid',
                    'created_at': '2024-01-14T09:00:00'
                },
                {
                    'title': '身份证号测试',
                    'amount': '2000.00',
                    'beneficiary_info': '受益人身份证号110101199001011234',
                    'status': 'approved',
                    'created_at': '2024-01-13T08:00:00'
                },
                {
                    'title': '家庭住址测试',
                    'amount': '1500.00',
                    'beneficiary_info': '受益人住址：北京市朝阳区某某街道',
                    'status': 'approved',
                    'created_at': '2024-01-12T07:00:00'
                },
                {
                    'title': '无敏感信息测试',
                    'amount': '1000.00',
                    'beneficiary_info': '无敏感信息的普通描述',
                    'status': 'approved',
                    'created_at': '2024-01-11T06:00:00'
                }
            ],
            created_by=self.admin_user
        )
        
        serializer = PublicReportDetailSerializer(report)
        data = serializer.data
        
        self.assertIn('recent_expenses', data)
        self.assertEqual(len(data['recent_expenses']), 5)
        
        for exp in data['recent_expenses']:
            self.assertIn('title', exp)
            self.assertIn('amount', exp)
            self.assertIn('beneficiary_info_masked', exp)
            self.assertIn('status', exp)
            self.assertIn('created_at', exp)
            self.assertNotIn('beneficiary_info', exp)
        
        self.assertEqual(data['recent_expenses'][0]['beneficiary_info_masked'], '病种信息已隐藏')
        self.assertEqual(data['recent_expenses'][1]['beneficiary_info_masked'], '银行账户已隐藏')
        self.assertEqual(data['recent_expenses'][2]['beneficiary_info_masked'], '身份证号已隐藏')
        self.assertEqual(data['recent_expenses'][3]['beneficiary_info_masked'], '家庭住址已隐藏')
        self.assertEqual(data['recent_expenses'][4]['beneficiary_info_masked'], '无敏感信息的普通描述')
    
    def test_mask_name_function(self):
        self.assertEqual(mask_name(''), '')
        self.assertEqual(mask_name(None), None)
        self.assertEqual(mask_name('张'), '*')
        self.assertEqual(mask_name('张三'), '张*')
        self.assertEqual(mask_name('张三丰'), '张*丰')
        self.assertEqual(mask_name('张三李四'), '张**四')
        self.assertEqual(mask_name('欧阳铁柱'), '欧**柱')
    
    def test_mask_beneficiary_info_function(self):
        self.assertEqual(mask_beneficiary_info(''), '')
        self.assertEqual(mask_beneficiary_info(None), None)
        
        self.assertEqual(mask_beneficiary_info('患者患有白血病'), '病种信息已隐藏')
        self.assertEqual(mask_beneficiary_info('地址：北京市朝阳区'), '家庭住址已隐藏')
        self.assertEqual(mask_beneficiary_info('身份证号110101199001011234'), '身份证号已隐藏')
        self.assertEqual(mask_beneficiary_info('银行卡号6222021234567890'), '银行账户已隐藏')
        
        self.assertEqual(mask_beneficiary_info('普通描述，无敏感信息'), '普通描述，无敏感信息')
    
    def test_serializer_empty_transactions_and_expenses(self):
        report = PublicReportSnapshot.objects.create(
            project=self.project,
            snapshot_date=timezone.now(),
            project_name='测试公益项目',
            project_description='测试描述',
            total_income=Decimal('0.00'),
            total_expense=Decimal('0.00'),
            balance=Decimal('0.00'),
            recent_transactions=None,
            recent_expenses=None,
            created_by=self.admin_user
        )
        
        serializer = PublicReportDetailSerializer(report)
        data = serializer.data
        
        self.assertEqual(data['recent_transactions'], [])
        self.assertEqual(data['recent_expenses'], [])
    
    def test_serializer_output_contains_all_required_fields(self):
        report = PublicReportSnapshot.objects.create(
            project=self.project,
            snapshot_date=timezone.now(),
            project_name='测试公益项目',
            project_description='测试描述',
            total_income=Decimal('10000.00'),
            total_expense=Decimal('2000.00'),
            balance=Decimal('8000.00'),
            recent_transactions=[],
            recent_expenses=[],
            created_by=self.admin_user
        )
        
        serializer = PublicReportDetailSerializer(report)
        data = serializer.data
        
        expected_fields = [
            'id', 'project_name', 'snapshot_date', 'project_description',
            'total_income', 'total_expense', 'balance',
            'recent_transactions', 'recent_expenses', 'created_at'
        ]
        
        for field in expected_fields:
            self.assertIn(field, data)
        
        self.assertNotIn('project', data)
        self.assertNotIn('created_by', data)
