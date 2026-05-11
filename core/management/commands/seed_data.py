from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone

from core.models import UserAccount

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed initial data for the charity system'

    def handle(self, *args, **options):
        self.stdout.write('Seeding initial data...')
        
        self.create_test_users()
        
        self.stdout.write(self.style.SUCCESS('Successfully seeded initial data!'))

    def create_test_users(self):
        users_data = [
            {
                'username': 'admin',
                'email': 'admin@charity.example.com',
                'password': 'admin123',
                'first_name': '系统',
                'last_name': '管理员',
                'role': UserAccount.ROLE_ADMIN,
                'is_staff': True,
                'is_superuser': True,
                'phone': '13800138001',
                'department': '系统管理部',
            },
            {
                'username': 'finance',
                'email': 'finance@charity.example.com',
                'password': 'finance123',
                'first_name': '李',
                'last_name': '财务',
                'role': UserAccount.ROLE_FINANCE,
                'is_staff': True,
                'is_superuser': False,
                'phone': '13800138002',
                'department': '财务部',
            },
            {
                'username': 'pm1',
                'email': 'pm1@charity.example.com',
                'password': 'pm123',
                'first_name': '王',
                'last_name': '项目',
                'role': UserAccount.ROLE_PROJECT_MANAGER,
                'is_staff': False,
                'is_superuser': False,
                'phone': '13800138003',
                'department': '项目部',
            },
        ]
        
        for user_data in users_data:
            password = user_data.pop('password')
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                defaults=user_data
            )
            if created:
                user.set_password(password)
                user.save()
                self.stdout.write(f'Created user: {user.username} ({user.get_role_display()})')
            else:
                self.stdout.write(f'User already exists: {user.username}')
        
        self.stdout.write('Test users created successfully!')
        self.stdout.write('')
        self.stdout.write('Test Accounts:')
        self.stdout.write('  - Admin: username=admin, password=admin123')
        self.stdout.write('  - Finance: username=finance, password=finance123')
        self.stdout.write('  - Project Manager: username=pm1, password=pm123')
