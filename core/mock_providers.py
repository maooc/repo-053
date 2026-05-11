import uuid
from decimal import Decimal
from datetime import datetime
from typing import Any, Optional
from dataclasses import dataclass


@dataclass
class MockPaymentResult:
    success: bool
    transaction_id: str
    amount: Decimal
    status: str
    payment_method: str
    created_at: datetime
    error_message: Optional[str] = None


@dataclass
class MockBankTransaction:
    bank_transaction_id: str
    amount: Decimal
    transaction_type: str
    counterparty_name: str
    counterparty_account: str
    reference: str
    transaction_date: datetime
    status: str


@dataclass
class MockInvoice:
    invoice_number: str
    invoice_code: str
    amount: Decimal
    tax_amount: Decimal
    buyer_name: str
    seller_name: str
    invoice_date: datetime
    status: str
    pdf_url: Optional[str] = None


@dataclass
class MockStorageResult:
    success: bool
    file_key: str
    file_url: str
    file_size: int
    content_type: str
    created_at: datetime


class MockPaymentProvider:
    PAYMENT_METHODS = ['alipay', 'wechat', 'bank_transfer', 'offline']
    
    @classmethod
    def create_payment(
        cls,
        amount: Decimal,
        payment_method: str = 'bank_transfer',
        donor_name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> MockPaymentResult:
        if payment_method not in cls.PAYMENT_METHODS:
            return MockPaymentResult(
                success=False,
                transaction_id='',
                amount=amount,
                status='failed',
                payment_method=payment_method,
                created_at=datetime.now(),
                error_message=f'不支持的支付方式: {payment_method}'
            )
        
        transaction_id = f'PAY-{uuid.uuid4().hex[:12].upper()}'
        
        return MockPaymentResult(
            success=True,
            transaction_id=transaction_id,
            amount=amount,
            status='completed',
            payment_method=payment_method,
            created_at=datetime.now(),
        )
    
    @classmethod
    def get_payment_status(cls, transaction_id: str) -> MockPaymentResult:
        return MockPaymentResult(
            success=True,
            transaction_id=transaction_id,
            amount=Decimal('0'),
            status='completed',
            payment_method='mock',
            created_at=datetime.now(),
        )


class MockBankProvider:
    @classmethod
    def fetch_transactions(
        cls,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> list[MockBankTransaction]:
        transactions = [
            MockBankTransaction(
                bank_transaction_id=f'BANK-{uuid.uuid4().hex[:10].upper()}',
                amount=Decimal('10000.00'),
                transaction_type='credit',
                counterparty_name='张三',
                counterparty_account='6222****1234',
                reference='公益捐赠',
                transaction_date=datetime.now(),
                status='completed',
            ),
            MockBankTransaction(
                bank_transaction_id=f'BANK-{uuid.uuid4().hex[:10].upper()}',
                amount=Decimal('5000.00'),
                transaction_type='debit',
                counterparty_name='李四',
                counterparty_account='6228****5678',
                reference='资助款',
                transaction_date=datetime.now(),
                status='completed',
            ),
        ]
        return transactions
    
    @classmethod
    def create_transfer(
        cls,
        amount: Decimal,
        to_account: str,
        to_name: str,
        reference: str,
    ) -> MockBankTransaction:
        return MockBankTransaction(
            bank_transaction_id=f'TRF-{uuid.uuid4().hex[:10].upper()}',
            amount=amount,
            transaction_type='debit',
            counterparty_name=to_name,
            counterparty_account=to_account[-4:] if len(to_account) > 4 else to_account,
            reference=reference,
            transaction_date=datetime.now(),
            status='completed',
        )


class MockInvoiceProvider:
    @classmethod
    def create_invoice(
        cls,
        amount: Decimal,
        buyer_name: str,
        seller_name: str = '公益基金会',
        item_description: str = '公益捐赠',
    ) -> MockInvoice:
        invoice_number = f'INV-{datetime.now().strftime("%Y%m%d")}-{uuid.uuid4().hex[:6].upper()}'
        invoice_code = f'CODE-{uuid.uuid4().hex[:8].upper()}'
        tax_amount = Decimal('0.00')
        
        return MockInvoice(
            invoice_number=invoice_number,
            invoice_code=invoice_code,
            amount=amount,
            tax_amount=tax_amount,
            buyer_name=buyer_name,
            seller_name=seller_name,
            invoice_date=datetime.now(),
            status='issued',
            pdf_url=f'https://mock-storage.example.com/invoices/{invoice_number}.pdf',
        )
    
    @classmethod
    def get_invoice(cls, invoice_number: str) -> Optional[MockInvoice]:
        return MockInvoice(
            invoice_number=invoice_number,
            invoice_code=f'CODE-{uuid.uuid4().hex[:8].upper()}',
            amount=Decimal('0'),
            tax_amount=Decimal('0'),
            buyer_name='',
            seller_name='公益基金会',
            invoice_date=datetime.now(),
            status='issued',
        )


class MockStorageProvider:
    @classmethod
    def upload_file(
        cls,
        file_content: bytes,
        file_name: str,
        content_type: str = 'application/octet-stream',
    ) -> MockStorageResult:
        file_key = f'{datetime.now().strftime("%Y/%m/%d")}/{uuid.uuid4().hex}_{file_name}'
        
        return MockStorageResult(
            success=True,
            file_key=file_key,
            file_url=f'https://mock-storage.example.com/{file_key}',
            file_size=len(file_content),
            content_type=content_type,
            created_at=datetime.now(),
        )
    
    @classmethod
    def get_file_url(cls, file_key: str, expires_in: int = 3600) -> str:
        return f'https://mock-storage.example.com/{file_key}?token={uuid.uuid4().hex}&expires={expires_in}'
    
    @classmethod
    def delete_file(cls, file_key: str) -> bool:
        return True


payment_provider = MockPaymentProvider()
bank_provider = MockBankProvider()
invoice_provider = MockInvoiceProvider()
storage_provider = MockStorageProvider()
