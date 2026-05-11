import uuid
from typing import Any, Optional
from django.utils import timezone

from core.models import AuditLog, UserAccount


def mask_name(name: str) -> str:
    if not name:
        return name
    if len(name) <= 1:
        return '*'
    elif len(name) == 2:
        return name[0] + '*'
    else:
        return name[0] + '*' * (len(name) - 2) + name[-1]


def mask_phone(phone: str) -> str:
    if not phone or len(phone) < 7:
        return '***'
    return phone[:3] + '****' + phone[-4:]


def mask_beneficiary_info(info: str) -> str:
    if not info:
        return info
    sensitive_patterns = [
        ('病种信息已隐藏', ['白血病', '癌症', '肿瘤', '艾滋病', '肝病', '肾病', '糖尿病', '心脏病', '遗传病']),
        ('家庭住址已隐藏', ['地址', '住址', '居住', '小区', '街道', '门牌号']),
        ('身份证号已隐藏', ['身份证', '证件号', '1101', '3101', '4401', '4403']),
        ('银行账户已隐藏', ['银行', '卡号', '账户']),
    ]
    
    result = info
    for replacement, keywords in sensitive_patterns:
        for keyword in keywords:
            if keyword in result:
                result = replacement
                break
    
    return result


def generate_transaction_reference() -> str:
    timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
    uuid_str = str(uuid.uuid4())[:8].upper()
    return f'TXN-{timestamp}-{uuid_str}'


def generate_payment_reference() -> str:
    timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
    uuid_str = str(uuid.uuid4())[:6].upper()
    return f'PAY-{timestamp}-{uuid_str}'


def create_audit_log(
    user: UserAccount,
    action: str,
    model_name: str,
    object_id: int,
    object_repr: str,
    changes: Optional[dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> AuditLog:
    return AuditLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        object_id=object_id,
        object_repr=object_repr[:255],
        changes=changes,
        ip_address=ip_address,
        user_agent=user_agent,
    )
