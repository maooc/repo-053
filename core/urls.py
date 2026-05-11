from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from core.views import (
    login_view,
    CharityProjectViewSet,
    FundTransactionViewSet,
    ExpenseRequestViewSet,
    PublicReportSnapshotViewSet,
    AuditLogViewSet,
    register_donation,
    generate_public_report,
)

router = DefaultRouter()
router.register(r'projects', CharityProjectViewSet, basename='project')
router.register(r'transactions', FundTransactionViewSet, basename='transaction')
router.register(r'expense-requests', ExpenseRequestViewSet, basename='expense-request')
router.register(r'reports', PublicReportSnapshotViewSet, basename='report')
router.register(r'audit-logs', AuditLogViewSet, basename='audit-log')

urlpatterns = [
    path('login/', login_view, name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('donations/register/', register_donation, name='register-donation'),
    path('reports/generate/', generate_public_report, name='generate-report'),
    path('', include(router.urls)),
]
