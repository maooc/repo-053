# 公益捐赠项目与资金透明台账系统 MVP

## 项目简介

这是一个公益捐赠项目与资金透明台账系统的 MVP 后端实现，基于 Python 3.12 + Django 5 + Django REST Framework + PostgreSQL 技术栈开发。

## 技术栈

- **语言**: Python 3.12
- **框架**: Django 5.0
- **API**: Django REST Framework 3.15
- **数据库**: PostgreSQL 15
- **认证**: JWT (djangorestframework-simplejwt)
- **权限**: RBAC (基于角色的访问控制)
- **API 文档**: drf-spectacular (Swagger/ReDoc)
- **容器化**: Docker

## 系统角色

1. **管理员 (admin)**: 系统管理、创建公益项目、查看审计日志
2. **财务人员 (finance)**: 登记捐赠收入、审核支出申请、确认付款、生成公开摘要
3. **项目负责人 (project_manager)**: 查看项目、提交支出申请

## 核心功能

### 数据模型 (6张表)

1. **user_account** - 用户账户表（包含角色信息）
2. **charity_project** - 公益项目表
3. **fund_transaction** - 资金流水表（收入/支出记录）
4. **expense_request** - 支出申请表
5. **public_report_snapshot** - 公开摘要快照表
6. **audit_log** - 审计日志表

### API 端点 (12个以内)

1. **登录** - `POST /api/login/`
2. **项目列表** - `GET /api/projects/`
3. **创建项目** - `POST /api/projects/`
4. **登记捐赠收入** - `POST /api/donations/register/`
5. **项目余额** - `GET /api/projects/{id}/balance/`
6. **提交支出申请** - `POST /api/expense-requests/`
7. **审核支出通过** - `POST /api/expense-requests/{id}/approve/`
8. **审核支出驳回** - `POST /api/expense-requests/{id}/reject/`
9. **确认支出付款** - `POST /api/expense-requests/{id}/confirm_payment/`
10. **生成公开摘要** - `POST /api/reports/generate/`
11. **查看公开摘要** - `GET /api/reports/` / `GET /api/reports/{id}/`
12. **审计日志** - `GET /api/audit-logs/`

## 快速开始

### 环境要求

- Docker 20.10+

### 启动步骤

1. **克隆项目并进入目录**
```bash
cd 053_charity-donation-transparency-ledger-system
```

2. **构建 Docker 镜像**
```bash
docker build -t charity-app .
```

3. **运行容器**
```bash
docker run -d -p 18053:8000 --name charity-container charity-app
```

### 访问服务

- **API 服务**: http://localhost:18053/
- **API 文档 (Swagger)**: http://localhost:18053/api/schema/swagger-ui/
- **API 文档 (ReDoc)**: http://localhost:18053/api/schema/redoc/
- **Admin 后台**: http://localhost:18053/admin/

### 测试账号

| 用户名 | 密码 | 角色 | 说明 |
|--------|------|------|------|
| admin | admin123 | 管理员 | 系统管理员 |
| finance | finance123 | 财务人员 | 财务人员 |
| pm1 | pm123 | 项目负责人 | 项目负责人 |

## 验收测试步骤

### 1. 管理员创建 "困境儿童助学项目"

```bash
# 1. 管理员登录获取 Token
ADMIN_TOKEN=$(curl -s -X POST http://localhost:18053/api/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access'])")

# 2. 查看所有用户（获取项目负责人ID）
curl -X GET "http://localhost:18053/admin/core/useraccount/" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json"

# 或者直接创建项目（假设项目负责人用户ID为3）
curl -X POST http://localhost:18053/api/projects/ \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "困境儿童助学项目",
    "description": "帮助贫困地区儿童完成学业",
    "target_amount": 100000.00,
    "start_date": "2026-01-01",
    "end_date": "2026-12-31",
    "status": "active",
    "project_manager": 3
  }'
```

### 2. 财务登记 10000 元捐赠收入

```bash
# 1. 财务登录获取 Token
FINANCE_TOKEN=$(curl -s -X POST http://localhost:18053/api/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"finance","password":"finance123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access'])")

# 2. 登记捐赠收入（假设项目ID为1）
curl -X POST http://localhost:18053/api/donations/register/ \
  -H "Authorization: Bearer $FINANCE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "project": 1,
    "amount": 10000.00,
    "source_type": "donation",
    "donor_name": "张三",
    "donor_phone": "13800138000",
    "description": "个人捐赠用于困境儿童助学"
  }'
```

### 3. 查看项目余额

```bash
# 查看项目余额（项目ID为1）
curl -X GET http://localhost:18053/api/projects/1/balance/ \
  -H "Authorization: Bearer $FINANCE_TOKEN"
```

### 4. 项目负责人申请 3000 元支出

```bash
# 1. 项目负责人登录获取 Token
PM_TOKEN=$(curl -s -X POST http://localhost:18053/api/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"pm1","password":"pm123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access'])")

# 2. 提交支出申请
curl -X POST http://localhost:18053/api/expense-requests/ \
  -H "Authorization: Bearer $PM_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "project": 1,
    "title": "小明2026年春季学期学费",
    "amount": 3000.00,
    "beneficiary_info": "小明，男，10岁，家住云南省大理州某山村，父母在外务工，跟随爷爷奶奶生活，家庭困难无法承担学费",
    "description": "用于支付小明2026年春季学期的学费和书本费"
  }'
```

### 5. 财务审核并确认付款

```bash
# 1. 查看待审核的支出申请
curl -X GET "http://localhost:18053/api/expense-requests/?status=pending" \
  -H "Authorization: Bearer $FINANCE_TOKEN"

# 2. 审核通过（假设申请ID为1）
curl -X POST http://localhost:18053/api/expense-requests/1/approve/ \
  -H "Authorization: Bearer $FINANCE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"comment": "材料齐全，符合资助条件，同意通过"}'

# 3. 确认付款
curl -X POST http://localhost:18053/api/expense-requests/1/confirm_payment/ \
  -H "Authorization: Bearer $FINANCE_TOKEN"

# 4. 查看项目余额（应该为 10000 - 3000 = 7000）
curl -X GET http://localhost:18053/api/projects/1/balance/ \
  -H "Authorization: Bearer $FINANCE_TOKEN"
```

### 6. 生成公开摘要，敏感字段已脱敏

```bash
# 1. 生成公开摘要
curl -X POST http://localhost:18053/api/reports/generate/ \
  -H "Authorization: Bearer $FINANCE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"project_id": 1}'

# 2. 查看公开摘要列表
curl -X GET http://localhost:18053/api/reports/ \
  -H "Authorization: Bearer $FINANCE_TOKEN"

# 3. 查看具体公开摘要（脱敏后的内容），假设报告ID为1
curl -X GET http://localhost:18053/api/reports/1/ \
  -H "Authorization: Bearer $FINANCE_TOKEN"
```

### 7. 管理员查看审计日志

```bash
curl -X GET http://localhost:18053/api/audit-logs/ \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

## 核心设计说明

### 资金流水机制

- **余额不直接存储**：项目余额通过 `fund_transaction` 表汇总计算得出
- **收入处理**：登记捐赠时创建 `TYPE_INCOME` 类型的交易记录
- **支出处理**：支出申请审核通过后创建 `TYPE_EXPENSE` 类型的交易记录
- **驳回处理**：驳回操作不修改资金流水，只更新申请状态并记录审计日志

### 字段脱敏机制

- **个人姓名脱敏**：`张三` -> `张*`，`张三丰` -> `张*丰`
- **电话号码脱敏**：`13800138000` -> `138****8000`
- **受助信息脱敏**：包含敏感关键词的内容替换为预设提示
  - 包含疾病名称 -> "病种信息已隐藏"
  - 包含住址信息 -> "家庭住址已隐藏"
  - 包含证件号码 -> "身份证号已隐藏"
  - 包含银行信息 -> "银行账户已隐藏"

### Mock Provider

系统使用 Mock Provider 模拟外部服务：
- **MockPaymentProvider** - 模拟支付服务
- **MockBankProvider** - 模拟银行服务
- **MockInvoiceProvider** - 模拟电子票据服务
- **MockStorageProvider** - 模拟对象存储服务

### 审计日志

- 所有关键操作都会记录审计日志
- 日志记录包括：操作用户、操作类型、操作模型、对象ID、对象描述、变更内容、IP地址、用户代理
- 审计日志只读，不可修改或删除

## API 文档

启动服务后访问以下地址查看完整 API 文档：

- Swagger UI: http://localhost:18053/api/schema/swagger-ui/
- ReDoc: http://localhost:18053/api/schema/redoc/
- OpenAPI Schema: http://localhost:18053/api/schema/

## 开发说明

### 项目结构

```
053_charity-donation-transparency-ledger-system/
├── charity/                    # Django 项目配置
│   ├── __init__.py
│   ├── settings.py            # 项目设置
│   ├── urls.py                # 主路由
│   ├── wsgi.py
│   └── asgi.py
├── core/                       # 核心应用
│   ├── __init__.py
│   ├── admin.py               # Admin 配置
│   ├── apps.py
│   ├── models.py              # 数据模型
│   ├── serializers.py         # 序列化器
│   ├── views.py               # 视图
│   ├── urls.py                # 路由
│   ├── permissions.py         # 权限类
│   ├── utils.py               # 工具函数
│   ├── mock_providers.py      # Mock 服务
│   └── management/
│       ├── __init__.py
│       └── commands/
│           ├── __init__.py
│           └── seed_data.py   # 种子数据命令
├── Dockerfile                 # Docker 镜像配置
├── start.sh                   # 容器启动脚本
├── requirements.txt           # Python 依赖
├── .dockerignore              # Docker 忽略文件
├── .env.example               # 环境变量示例
├── manage.py                  # Django 管理脚本
└── README.md
```

### 添加新功能

1. 在 `core/models.py` 中定义数据模型
2. 在 `core/serializers.py` 中创建序列化器
3. 在 `core/views.py` 中实现视图逻辑
4. 在 `core/urls.py` 中配置路由
5. 在 `core/permissions.py` 中添加权限控制
6. 在 `core/admin.py` 中配置管理后台

### 常见问题

**Q: 如何查看容器日志？**
```bash
docker logs -f charity-container
```

**Q: 如何进入容器？**
```bash
docker exec -it charity-container bash
```

**Q: 如何重启容器？**
```bash
docker restart charity-container
```

**Q: 如何重新构建并运行？
```bash
docker stop charity-container
docker rm charity-container
docker build -t charity-app .
docker run -d -p 18053:8000 --name charity-container charity-app
```

## 许可证

本项目仅供学习和测试使用。
