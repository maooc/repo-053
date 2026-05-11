from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers, status, viewsets, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate

from core.models import (
    UserAccount,
    CharityProject,
    FundTransaction,
    ExpenseRequest,
    PublicReportSnapshot,
    AuditLog,
)
from core.serializers import (
    UserAccountSerializer,
    UserLoginSerializer,
    CharityProjectSerializer,
    CharityProjectCreateSerializer,
    FundTransactionSerializer,
    FundTransactionCreateSerializer,
    ExpenseRequestSerializer,
    ExpenseRequestCreateSerializer,
    ExpenseRequestReviewSerializer,
    PublicReportSnapshotSerializer,
    PublicReportGenerateSerializer,
    PublicReportDetailSerializer,
    AuditLogSerializer,
)
from core.permissions import (
    IsAdmin,
    IsFinance,
    IsAdminOrFinance,
    IsAdminOrProjectManager,
)
from core.utils import (
    generate_transaction_reference,
    generate_payment_reference,
    create_audit_log,
)
from core.mock_providers import payment_provider, bank_provider


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    serializer = UserLoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    username = serializer.validated_data['username']
    password = serializer.validated_data['password']
    
    user = authenticate(username=username, password=password)
    
    if user is None:
        return Response(
            {'error': '用户名或密码错误'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    if not user.is_active:
        return Response(
            {'error': '账户已被禁用'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    refresh = RefreshToken.for_user(user)
    
    create_audit_log(
        user=user,
        action=AuditLog.ACTION_LOGIN,
        model_name=AuditLog.MODEL_USER,
        object_id=user.id,
        object_repr=str(user),
        ip_address=request.META.get('REMOTE_ADDR'),
        user_agent=request.META.get('HTTP_USER_AGENT'),
    )
    
    return Response({
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': UserAccountSerializer(user).data,
    })


class CharityProjectViewSet(viewsets.ModelViewSet):
    queryset = CharityProject.objects.all().order_by('-created_at')
    serializer_class = CharityProjectSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [IsAdmin]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return CharityProjectCreateSerializer
        return CharityProjectSerializer
    
    def perform_create(self, serializer):
        project = serializer.save(created_by=self.request.user)
        
        create_audit_log(
            user=self.request.user,
            action=AuditLog.ACTION_CREATE,
            model_name=AuditLog.MODEL_PROJECT,
            object_id=project.id,
            object_repr=str(project),
            changes={'name': project.name},
            ip_address=self.request.META.get('REMOTE_ADDR'),
            user_agent=self.request.META.get('HTTP_USER_AGENT'),
        )
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def balance(self, request, pk=None):
        project = self.get_object()
        balance = project.get_balance()
        
        transactions = FundTransaction.objects.filter(project=project, is_valid=True)
        total_income = transactions.filter(
            transaction_type=FundTransaction.TYPE_INCOME
        ).aggregate(total=Sum('amount'))['total'] or 0
        total_expense = transactions.filter(
            transaction_type=FundTransaction.TYPE_EXPENSE
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        return Response({
            'project_id': project.id,
            'project_name': project.name,
            'total_income': total_income,
            'total_expense': total_expense,
            'balance': balance,
        })


class FundTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = FundTransaction.objects.all().order_by('-created_at')
    serializer_class = FundTransactionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project_id')
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        return queryset


@api_view(['POST'])
@permission_classes([IsAdminOrFinance])
def register_donation(request):
    serializer = FundTransactionCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    project = serializer.validated_data['project']
    amount = serializer.validated_data['amount']
    
    if amount <= 0:
        return Response(
            {'error': '捐赠金额必须大于0'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    payment_result = payment_provider.create_payment(
        amount=amount,
        donor_name=serializer.validated_data.get('donor_name'),
    )
    
    if not payment_result.success:
        return Response(
            {'error': payment_result.error_message},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    transaction = FundTransaction.objects.create(
        project=project,
        transaction_type=FundTransaction.TYPE_INCOME,
        amount=amount,
        source_type=serializer.validated_data.get('source_type', FundTransaction.SOURCE_DONATION),
        donor_name=serializer.validated_data.get('donor_name'),
        donor_phone=serializer.validated_data.get('donor_phone'),
        transaction_reference=generate_transaction_reference(),
        bank_reference=serializer.validated_data.get('bank_reference') or payment_result.transaction_id,
        description=serializer.validated_data.get('description'),
        created_by=request.user,
    )
    
    create_audit_log(
        user=request.user,
        action=AuditLog.ACTION_CREATE,
        model_name=AuditLog.MODEL_TRANSACTION,
        object_id=transaction.id,
        object_repr=str(transaction),
        changes={'amount': str(amount), 'project': project.name},
        ip_address=request.META.get('REMOTE_ADDR'),
        user_agent=request.META.get('HTTP_USER_AGENT'),
    )
    
    return Response(
        FundTransactionSerializer(transaction).data,
        status=status.HTTP_201_CREATED
    )


class ExpenseRequestViewSet(viewsets.ModelViewSet):
    queryset = ExpenseRequest.objects.all().order_by('-created_at')
    serializer_class = ExpenseRequestSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project_id')
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        status = self.request.query_params.get('status')
        if status:
            queryset = queryset.filter(status=status)
        return queryset
    
    def get_permissions(self):
        if self.action in ['create']:
            permission_classes = [IsAdminOrProjectManager]
        elif self.action in ['approve', 'reject', 'confirm_payment']:
            permission_classes = [IsAdminOrFinance]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def get_serializer_class(self):
        if self.action in ['create']:
            return ExpenseRequestCreateSerializer
        return ExpenseRequestSerializer
    
    def perform_create(self, serializer):
        project = serializer.validated_data['project']
        amount = serializer.validated_data['amount']
        
        if amount <= 0:
            raise serializers.ValidationError({'error': '申请金额必须大于0'})
        
        expense_request = serializer.save(
            created_by=self.request.user,
            status=ExpenseRequest.STATUS_PENDING,
        )
        
        create_audit_log(
            user=self.request.user,
            action=AuditLog.ACTION_CREATE,
            model_name=AuditLog.MODEL_EXPENSE,
            object_id=expense_request.id,
            object_repr=str(expense_request),
            changes={'title': expense_request.title, 'amount': str(amount)},
            ip_address=self.request.META.get('REMOTE_ADDR'),
            user_agent=self.request.META.get('HTTP_USER_AGENT'),
        )
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminOrFinance])
    def approve(self, request, pk=None):
        expense_request = self.get_object()
        
        if expense_request.status != ExpenseRequest.STATUS_PENDING:
            return Response(
                {'error': '只能审核待审核状态的申请'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        project = expense_request.project
        balance = project.get_balance()
        
        if balance < expense_request.amount:
            return Response(
                {'error': f'项目余额不足，当前余额: {balance}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = ExpenseRequestReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        expense_request.status = ExpenseRequest.STATUS_APPROVED
        expense_request.reviewed_by = request.user
        expense_request.review_comment = serializer.validated_data.get('comment', '')
        expense_request.reviewed_at = timezone.now()
        expense_request.save()
        
        FundTransaction.objects.create(
            project=project,
            transaction_type=FundTransaction.TYPE_EXPENSE,
            amount=expense_request.amount,
            source_type=FundTransaction.SOURCE_DONATION,
            description=f'支出申请通过: {expense_request.title}',
            transaction_reference=generate_transaction_reference(),
            created_by=request.user,
        )
        
        create_audit_log(
            user=request.user,
            action=AuditLog.ACTION_APPROVE,
            model_name=AuditLog.MODEL_EXPENSE,
            object_id=expense_request.id,
            object_repr=str(expense_request),
            changes={'status': 'approved', 'comment': serializer.validated_data.get('comment', '')},
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT'),
        )
        
        return Response(ExpenseRequestSerializer(expense_request).data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminOrFinance])
    def reject(self, request, pk=None):
        expense_request = self.get_object()
        
        if expense_request.status != ExpenseRequest.STATUS_PENDING:
            return Response(
                {'error': '只能驳回待审核状态的申请'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = ExpenseRequestReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        expense_request.status = ExpenseRequest.STATUS_REJECTED
        expense_request.reviewed_by = request.user
        expense_request.review_comment = serializer.validated_data.get('comment', '')
        expense_request.reviewed_at = timezone.now()
        expense_request.save()
        
        create_audit_log(
            user=request.user,
            action=AuditLog.ACTION_REJECT,
            model_name=AuditLog.MODEL_EXPENSE,
            object_id=expense_request.id,
            object_repr=str(expense_request),
            changes={'status': 'rejected', 'comment': serializer.validated_data.get('comment', '')},
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT'),
        )
        
        return Response(ExpenseRequestSerializer(expense_request).data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminOrFinance])
    def confirm_payment(self, request, pk=None):
        expense_request = self.get_object()
        
        if expense_request.status != ExpenseRequest.STATUS_APPROVED:
            return Response(
                {'error': '只能确认已通过审核的付款'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        bank_result = bank_provider.create_transfer(
            amount=expense_request.amount,
            to_account='mock_account',
            to_name='mock_beneficiary',
            reference=expense_request.title,
        )
        
        expense_request.status = ExpenseRequest.STATUS_PAID
        expense_request.paid_by = request.user
        expense_request.paid_at = timezone.now()
        expense_request.payment_reference = generate_payment_reference() or bank_result.bank_transaction_id
        expense_request.save()
        
        create_audit_log(
            user=request.user,
            action=AuditLog.ACTION_PAY,
            model_name=AuditLog.MODEL_EXPENSE,
            object_id=expense_request.id,
            object_repr=str(expense_request),
            changes={'status': 'paid', 'payment_reference': expense_request.payment_reference},
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT'),
        )
        
        return Response(ExpenseRequestSerializer(expense_request).data)
    
    def destroy(self, request, *args, **kwargs):
        expense_request = self.get_object()
        
        if expense_request.status in [ExpenseRequest.STATUS_APPROVED, ExpenseRequest.STATUS_PAID]:
            return Response(
                {'error': '已通过审核或已付款的支出申请不能删除'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        create_audit_log(
            user=request.user,
            action=AuditLog.ACTION_DELETE,
            model_name=AuditLog.MODEL_EXPENSE,
            object_id=expense_request.id,
            object_repr=str(expense_request),
            changes={'title': expense_request.title, 'amount': str(expense_request.amount), 'status': expense_request.status},
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT'),
        )
        
        return super().destroy(request, *args, **kwargs)


class PublicReportSnapshotViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PublicReportSnapshot.objects.all().order_by('-created_at')
    serializer_class = PublicReportDetailSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        project_id = self.request.query_params.get('project_id')
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        return queryset


@api_view(['POST'])
@permission_classes([IsAdminOrFinance])
def generate_public_report(request):
    serializer = PublicReportGenerateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    
    project_id = serializer.validated_data['project_id']
    
    try:
        project = CharityProject.objects.get(id=project_id)
    except CharityProject.DoesNotExist:
        return Response(
            {'error': '项目不存在'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    transactions = FundTransaction.objects.filter(project=project, is_valid=True)
    total_income = transactions.filter(
        transaction_type=FundTransaction.TYPE_INCOME
    ).aggregate(total=Sum('amount'))['total'] or 0
    total_expense = transactions.filter(
        transaction_type=FundTransaction.TYPE_EXPENSE
    ).aggregate(total=Sum('amount'))['total'] or 0
    balance = total_income - total_expense
    
    recent_transactions = list(
        transactions.filter(transaction_type=FundTransaction.TYPE_INCOME)[:10].values(
            'transaction_type', 'amount', 'donor_name', 'created_at'
        )
    )
    for t in recent_transactions:
        t['amount'] = str(t['amount']) if t.get('amount') else None
        t['created_at'] = t['created_at'].isoformat() if t.get('created_at') else None
    
    recent_expenses = list(
        ExpenseRequest.objects.filter(
            project=project,
            status__in=[ExpenseRequest.STATUS_APPROVED, ExpenseRequest.STATUS_PAID]
        )[:10].values(
            'title', 'amount', 'beneficiary_info', 'status', 'created_at'
        )
    )
    for e in recent_expenses:
        e['amount'] = str(e['amount']) if e.get('amount') else None
        e['created_at'] = e['created_at'].isoformat() if e.get('created_at') else None
    
    report = PublicReportSnapshot.objects.create(
        project=project,
        snapshot_date=timezone.now(),
        project_name=project.name,
        project_description=project.description,
        total_income=total_income,
        total_expense=total_expense,
        balance=balance,
        recent_transactions=recent_transactions,
        recent_expenses=recent_expenses,
        created_by=request.user,
    )
    
    create_audit_log(
        user=request.user,
        action=AuditLog.ACTION_REPORT,
        model_name=AuditLog.MODEL_REPORT,
        object_id=report.id,
        object_repr=str(report),
        changes={'project': project.name},
        ip_address=request.META.get('REMOTE_ADDR'),
        user_agent=request.META.get('HTTP_USER_AGENT'),
    )
    
    return Response(
        PublicReportDetailSerializer(report).data,
        status=status.HTTP_201_CREATED
    )


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.all().order_by('-created_at')
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdmin]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        model_name = self.request.query_params.get('model_name')
        if model_name:
            queryset = queryset.filter(model_name=model_name)
        action = self.request.query_params.get('action')
        if action:
            queryset = queryset.filter(action=action)
        return queryset
