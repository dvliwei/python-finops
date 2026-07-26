# 20 天 FastAPI 金融 Web 系统学习与开发计划

> 适用对象：具备 PHP、Go、Node 高级开发经验；每天 22:00-24:00，共 40 小时。

**目标：** 20 天后独立完成并线上部署一个模拟资金的“清算钱包与财务运营平台”。它支持运营人员登录、客户管理、钱包、充值与付款模拟、双分录账务、T+1 结算、报表、审计日志、异步任务、定时任务与监控。

**完成标准：** 在干净服务器上以 Docker Compose 启动后，可用浏览器登录管理后台，创建客户和钱包，完成充值与付款模拟，执行结算，查询报表和审计日志；关键金融规则有自动化测试。

**边界：** 这是工程学习 MVP，绝不接入真实支付渠道、真实资金或真实个人信息。真实金融业务还需要合规、安全审计、KYC/AML、灾备、对账和专业法律意见。

## 固定技术栈

| 领域 | 选择 |
| --- | --- |
| 语言与依赖 | Python 3.12+、`uv`、Ruff、mypy、pytest |
| Web | FastAPI、Pydantic v2、Jinja2、Uvicorn |
| 数据 | PostgreSQL、SQLAlchemy 2.0 Async、asyncpg、Alembic |
| 缓存与任务 | Redis、Celery、Celery Beat |
| 安全 | JWT、`pwdlib[argon2]`、RBAC、环境变量配置 |
| 可观测性 | structlog JSON 日志、Prometheus 指标、健康检查 |
| 部署 | Docker Compose、Nginx、Linux 云主机、HTTPS |

选择“模块化单体”而非微服务。FastAPI 负责异步 I/O 的 API；Celery 负责支付模拟、结算和报表快照等离线任务；PostgreSQL 是唯一事实来源，Redis 不存最终余额或支付状态。

## 项目结构

```text
finops/
  src/finops/
    api/                 # routers、依赖、页面和错误响应
    core/                # settings、数据库、日志、metrics、安全
    modules/
      identity/          # 用户、JWT、RBAC
      customers/         # 客户资料
      wallets/           # 钱包、可用/冻结余额
      ledger/            # 科目、凭证、借贷分录
      payments/          # 充值、付款、退款、幂等和状态机
      settlements/       # T+1 批次与结算明细
      reports/           # 余额、流水、结算、财务汇总报表
      audit/             # 不可变审计记录
    tasks/               # Celery app、任务和 beat 调度
    templates/           # 简洁运营后台
  migrations/
  tests/
    unit/ integration/ e2e/
  compose.yaml
  Dockerfile
  nginx/
  docs/
```

## 全程不可破坏的规则

- 金额一律使用 Python `Decimal` 和 PostgreSQL `NUMERIC(20, 4)`；禁用 `float`。
- 每一张 `journal_entry` 至少两条分录，且借方总额永远等于贷方总额。
- 每个写操作携带 `Idempotency-Key`；最终幂等记录必须落 PostgreSQL。
- 支付状态必须按状态机流转：`PENDING -> PROCESSING -> SUCCEEDED | FAILED`，退款从 `SUCCEEDED -> REFUNDED`。
- 钱包扣款、支付状态变更、账务分录和审计日志在同一 PostgreSQL 事务中完成；扣款时使用行锁。
- Redis 仅用于缓存、限流、任务队列和短期协调；不能作为资金状态来源。
- 每晚最后 20 分钟跑测试、格式化和提交。第 1 天初始化 Git；建议每天一个小提交。

## 每晚节奏

- 22:00-22:30：阅读官方文档或完成一个小练习，记录 3 条新知识。
- 22:30-23:40：先写一个失败测试，再写最小实现，避免只读不练。
- 23:40-24:00：运行验收命令、更新 `README.md`、提交代码并记录明天的第一步。

## 20 天日程

### Day 1：Python 差异与项目底座

- 学习：`pyproject.toml`、虚拟环境、类型标注、`dataclass`、`Enum`、`Decimal`、异常链；将它们与 Go 的 struct/error、PHP 的 value object 对照。
- 开发：创建仓库、`src` 布局、`uv` 依赖、Ruff/mypy/pytest 配置、`.env.example`、FastAPI app、`GET /health/live`，并用 Compose 启动 PostgreSQL 与 Redis。
- 测试：先写 `tests/unit/test_health.py`，断言响应为 `200` 和 `{"status": "ok"}`；再实现路由。
- 验收：`docker compose up -d postgres redis`、`uv run pytest`、`uv run ruff check .` 均成功；`/docs` 可打开。
- 提交：`chore: bootstrap FastAPI financial platform`。

### Day 2：FastAPI、异步与统一错误契约

- 学习：`async def` 仅用于可等待 I/O；依赖注入、Pydantic 输入/输出模型、lifespan、中间件、HTTP 状态码。不要为 CPU 密集任务滥用 `async`。
- 开发：实现 `RequestIdMiddleware`、全局异常处理器和错误模型：`{"code", "message", "request_id", "details"}`；增加 `/health/ready`，检查数据库与 Redis。
- 测试：覆盖验证错误 `422`、业务错误 `409` 和未处理错误 `500` 不泄露堆栈；每个响应必须有 `X-Request-ID`。
- 验收：故意提交非法请求后，JSON 响应结构稳定，日志里能用同一个 request ID 检索。
- 提交：`feat: add API error and request tracing conventions`。

### Day 3：异步 PostgreSQL 与迁移

- 学习：SQLAlchemy 2.0 的 `AsyncSession`、事务边界、仓储模式、Alembic migration；理解 ORM session 不是跨请求缓存。
- 开发：创建 `core/database.py`、UUID/时间戳基类、数据库会话依赖；编写初始迁移，包含 `users`、`roles`、`user_roles`、`customers` 和 `audit_logs`。
- 测试：用临时 PostgreSQL 执行迁移；创建客户后重新读取，验证事务提交与回滚行为。
- 验收：`uv run alembic upgrade head` 后能查询全部表；`uv run alembic downgrade -1` 在本地可逆。
- 提交：`feat: add async database foundation and migrations`。

### Day 4：认证与 RBAC

- 学习：Argon2 密码哈希、JWT 的签发/过期/验证、认证与授权的区别；角色仅设 `admin`、`operator`、`auditor` 三种。
- 开发：实现 `POST /api/v1/auth/login`、`get_current_user()`、`require_roles(*roles)`；为开发环境生成一个管理员 seed 命令。
- 测试：错误密码返回 `401`；过期 token 返回 `401`；`auditor` 调用客户写接口返回 `403`；`operator` 可读取允许资源。
- 验收：用 Swagger 登录后，受保护接口会自动带 Bearer token。
- 提交：`feat: add JWT authentication and role authorization`。

### Day 5：客户、账户与钱包

- 学习：聚合根、DTO 与 ORM 模型的边界；数据库唯一约束应承担最终一致性保障。
- 开发：增加 `customers`、`wallets`、`wallet_balances` 表及模块服务；实现客户 CRUD、创建钱包、按客户查钱包和余额的 API。
- 测试：同一客户的同币种钱包只能存在一个；无效客户不可创建钱包；所有余额默认 `0.0000`。
- 验收：运营人员能创建客户和钱包；审计表记录 `customer.created`、`wallet.created`。
- 提交：`feat: add customer and wallet management`。

### Day 6：双分录账本核心

- 学习：资产、负债、收入、费用；本项目用三个核心科目：`PLATFORM_CASH`、`CUSTOMER_WALLET_LIABILITY`、`MERCHANT_PAYABLE`。理解余额不是简单加减字段。
- 开发：建立 `ledger_accounts`、`journal_entries`、`ledger_postings`；实现 `post_journal(session, entry) -> JournalEntry`，数据库层和服务层都校验借贷平衡。
- 测试：不平衡凭证、零金额分录、少于两条分录都失败；平衡凭证原子写入成功。
- 验收：充值会计示例可手工记账：借 `PLATFORM_CASH`，贷 `CUSTOMER_WALLET_LIABILITY`，且总额相等。
- 提交：`feat: add balanced double-entry ledger`。

### Day 7：充值、幂等与支付领域模型

- 学习：幂等键、命令对象、支付状态机、悲观锁；区分“创建支付意图”与“支付最终成功”。
- 开发：增加 `payments` 表和唯一约束 `(actor_id, idempotency_key)`；实现 `POST /payments/topups` 创建 `PENDING` 充值，重复请求返回原支付单。
- 测试：同 key 两次请求只产生一条 `payment`；金额小于等于零返回 `422`；非法状态流转返回 `409`。
- 验收：支付单具有不可变业务编号、状态、请求金额、幂等键、创建人与审计记录。
- 提交：`feat: add idempotent payment intents`。

### Day 8：Celery 异步支付模拟与回调

- 学习：FastAPI `BackgroundTasks` 只适合小型同进程工作；可靠支付处理使用独立 Celery worker。理解任务至少一次投递，因此回调也必须幂等。
- 开发：配置 `tasks/celery_app.py` 和 `process_payment(payment_id)`。任务将 `PENDING` 变为 `PROCESSING`，模拟渠道结果，再在一个事务中写最终状态、钱包余额、账务凭证与审计日志。
- 测试：Celery eager 模式下成功充值使余额增加；重复执行同一任务不重复入账；失败回调不增加余额。
- 验收：运行 `celery -A finops.tasks.celery_app worker -l INFO` 后，API 创建的充值能自动变为 `SUCCEEDED`。
- 提交：`feat: process topups asynchronously with idempotent callbacks`。

### Day 9：付款、冻结余额与并发控制

- 学习：在资金系统中，“可用余额”与“冻结余额”的意义；`SELECT ... FOR UPDATE` 防止并发透支。
- 开发：实现 `POST /payments`。支付成功时在事务内锁钱包，校验可用余额，写凭证“借客户钱包负债、贷商户应付”，减少可用余额；失败时不写最终分录。
- 测试：余额 100 的钱包支付 80 成功，余额 20；支付 30 返回 `INSUFFICIENT_FUNDS`；两个并发 80 支付最多一个成功。
- 验收：客户交易流水可关联支付、凭证和分录，且每笔成功付款借贷平衡。
- 提交：`feat: add concurrency-safe wallet payments`。

### Day 10：T+1 结算与定时任务

- 学习：付款完成与向商户清算是两个不同事件；Celery Beat 需要单实例调度以避免重复批次。
- 开发：增加 `settlement_batches` 和 `settlement_items`；实现 `create_daily_settlement(run_date)`、`process_settlement_batch(batch_id)`。结算时将 `MERCHANT_PAYABLE` 转至 `PLATFORM_CASH` 的实际出款模拟凭证。
- 测试：同一日期最多一个批次；只选取 `SUCCEEDED` 且未结算付款；重跑任务不生成重复结算项。
- 验收：手动触发任务后可看到 `OPEN -> PROCESSING -> COMPLETED` 批次状态和明细。
- 提交：`feat: add idempotent T+1 settlement batches`。

### Day 11：财务与业务报表

- 学习：查询模型可与写模型分离；报表必须标注统计时间、过滤条件与生成来源。
- 开发：实现四个只读接口和页面：客户钱包余额、交易流水、结算批次、财务汇总（平台现金、客户钱包负债、商户应付）；支持日期、客户、状态分页筛选。
- 测试：固定账务样本的每个聚合金额正确；无权限角色不可读取财务汇总；空数据返回空列表而不是错误。
- 验收：完成“充值 100、支付 30、结算 30”后，四份报表的数字与分录一致。
- 提交：`feat: add operational and financial reporting`。

### Day 12：Redis 缓存、限流与失效策略

- 学习：缓存一致性、cache-aside、令牌桶限流；不要用 Redis 的值作为余额判断依据。
- 开发：缓存高频余额报表 60 秒；支付成功、退款和结算完成后删除相关缓存；为登录和支付意图接口添加按用户/IP 的 Redis 限流。
- 测试：首次读取命中数据库、第二次使用缓存；支付后缓存失效；超过限定次数返回 `429`。
- 验收：Redis 不可用时，写资金操作安全失败或绕过可选读缓存，绝不读取错误余额。
- 提交：`feat: add Redis cache invalidation and rate limits`。

### Day 13：审计日志与后台页面

- 学习：审计日志与应用日志的职责不同；前者回答“谁改变了什么”，后者用于诊断运行故障。
- 开发：统一 `AuditService.record()`；为客户、钱包、支付、结算写审计事件。用 Jinja2 创建登录页、仪表盘、客户列表、钱包详情、支付列表、结算和报表页面。
- 测试：一个付款成功路径产生包含 actor、action、entity ID、business ID、request ID 的审计记录；页面未登录时重定向登录。
- 验收：不使用 Swagger 也可以在浏览器执行演示主流程并查看审计记录。
- 提交：`feat: add audit trail and operations dashboard`。

### Day 14：退款与故障补偿

- 学习：金融系统不“删除交易”，而是写反向/补偿凭证；理解 saga 与最终一致性的适用边界。
- 开发：实现 `POST /payments/{payment_id}/refunds`。仅成功未结算付款可退款；建立退款支付单和反向分录，恢复钱包可用余额。
- 测试：退款金额不可超过原付款；已结算付款退款返回明确状态冲突；退款分录与原付款影响方向相反。
- 验收：支付 30 后退款 30，钱包、商户应付、账务汇总均恢复到支付前状态。
- 提交：`feat: add compensated payment refunds`。

### Day 15：端到端测试与资金规则加固

- 学习：测试金字塔、fixture 隔离、事务回滚、集成测试为何必须连接真实 PostgreSQL。
- 开发：补齐 `tests/unit`、`tests/integration` 和 `tests/e2e`；用 Docker 或 Testcontainers 提供 PostgreSQL 与 Redis；为结算重跑、重复回调、并发扣款和退款补齐回归测试。
- 测试：建立单一演示场景：登录 -> 创建客户/钱包 -> 充值 -> 付款 -> 结算 -> 报表 -> 审计；用 HTTPX 自动执行。
- 验收：`uv run pytest` 全绿，测试失败时不会留下跨用例数据。
- 提交：`test: cover end-to-end financial operations flow`。

### Day 16：结构化日志、指标和运行健康度

- 学习：日志、指标、trace 的区别；避免记录 token、密码、完整身份证件和银行卡信息。
- 开发：用 structlog 输出 JSON；增加 `request_id`、`actor_id`、`payment_id`、`settlement_batch_id`。暴露 `/metrics`，至少记录 HTTP 请求数/耗时、支付状态计数、Celery 任务失败数和结算耗时。
- 测试：测试日志脱敏；访问 `/metrics` 可找到预期 metric 名称；`/health/live` 与 `/health/ready` 意义不同。
- 验收：遇到模拟支付失败时，可通过业务编号从日志和指标定位故障。
- 提交：`feat: add structured observability`。

### Day 17：容器化与本地生产演练

- 学习：容器镜像分层、非 root 用户、环境变量注入、服务依赖和重启策略。
- 开发：编写多阶段 `Dockerfile`、生产 `compose.yaml`、Nginx 反向代理配置、`.env.production.example`；容器包括 `api`、`worker`、`beat`、`postgres`、`redis`、`nginx`。
- 测试：从空环境 `docker compose up --build`；运行 Alembic migration 和 seed；重启 worker 后任务可继续处理。
- 验收：浏览器从 Nginx 访问页面，API、worker、beat 均有独立健康状态。
- 提交：`feat: containerize financial platform services`。

### Day 18：生产配置、安全检查与备份演练

- 学习：HTTPS、反向代理、CORS、可信 host、密钥轮换、PostgreSQL 备份和恢复基本操作。
- 开发：关闭生产 debug、限制 CORS、设置安全响应头、禁止默认密码；编写 `scripts/backup_db.sh` 和 `docs/operations.md`，说明迁移、备份、恢复、查看日志和回滚镜像步骤。
- 测试：启动时缺少 `SECRET_KEY` 或数据库 URL 必须失败；备份文件可恢复到本地测试库；日志不包含密钥。
- 验收：完成一次备份 -> 恢复 -> 报表校验，且生产配置不会使用 `.env.example` 的默认值。
- 提交：`docs: add production hardening and recovery runbook`。

### Day 19：线上部署

- 学习：使用任意 Linux 云主机时的最低实践：SSH key、最小开放端口、UFW、防火墙、域名 DNS、Let's Encrypt 证书更新。
- 开发：准备 Ubuntu LTS 云主机与域名；上传仓库或拉取 Git，填入服务器专用 `.env`，执行迁移后启动 Compose。Nginx 提供 HTTPS，数据库和 Redis 不暴露公网端口。
- 测试：从本机浏览器访问域名；登录并执行一条模拟充值；检查 worker、beat、Nginx 日志；重启服务器后服务自动恢复。
- 验收：公开 HTTPS URL 正常工作，`/health/live` 可访问，管理页面和 OpenAPI 文档可用。
- 提交：`chore: document production deployment`。

### Day 20：发布验收、演示与复盘

- 学习：发布清单、故障演练、README 面向使用者而非作者的写法。
- 开发：完成 README：架构图、快速启动、环境变量、演示账号创建、API 示例、账务规则、已知限制和线上 URL；保存一份演示数据脚本。
- 测试：从干净环境完整跑一遍：登录 -> 客户 -> 钱包 -> 充值 100 -> 支付 30 -> 结算 30 -> 查询财务汇总 -> 退款场景。截图或录屏留档。
- 验收：所有测试绿色；代码格式与类型检查通过；线上演示可在 5 分钟内完成；列出下一阶段的三项改进：对账、真实渠道适配器、Prometheus/Grafana 告警。
- 提交：`docs: publish deployment and demo guide`，并打 `v0.1.0` tag。

## 必须掌握的领域接口

计划中所有模块围绕这些稳定接口实现，避免 API route 直接操作 ORM：

```python
async def post_journal(session: AsyncSession, command: PostJournal) -> JournalEntry: ...

async def create_topup(
    session: AsyncSession, actor: CurrentUser, command: CreateTopup
) -> Payment: ...

async def create_payment(
    session: AsyncSession, actor: CurrentUser, command: CreatePayment
) -> Payment: ...

async def complete_payment(session: AsyncSession, payment_id: UUID) -> Payment: ...

async def create_daily_settlement(
    session: AsyncSession, run_date: date
) -> SettlementBatch: ...
```

`complete_payment()` 与 `create_daily_settlement()` 必须在可重试的数据库事务内实现，并先判断当前状态，确保 Celery 的重复投递不会重复记账。

## 关键账务例子

| 业务 | 借方 | 贷方 | 影响 |
| --- | --- | --- | --- |
| 客户充值 100 | 平台现金 100 | 客户钱包负债 100 | 钱包可用余额 +100 |
| 客户付款 30 | 客户钱包负债 30 | 商户应付 30 | 钱包可用余额 -30 |
| T+1 结算 30 | 商户应付 30 | 平台现金 30 | 向商户模拟出款 |
| 支付退款 30 | 商户应付 30 | 客户钱包负债 30 | 钱包可用余额 +30 |

## 学习资料顺序

1. FastAPI：类型、依赖注入、异步、测试、安全、模板和 Docker。
2. SQLAlchemy：`AsyncSession`、事务、关系、查询与 migration。
3. Celery：任务可靠性、重试、beat 周期调度和幂等。
4. PostgreSQL：事务隔离、行锁、`NUMERIC`、索引、备份恢复。
5. Docker Compose：多服务编排、环境变量和生产部署。

官方资料：

- [FastAPI 异步并发说明](https://fastapi.tiangolo.com/async/)
- [SQLAlchemy asyncio 扩展](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Celery 周期任务](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html)
- [Docker Compose 文档](https://docs.docker.com/compose/)

## 每日复盘模板

```text
今天完成：
今天新学到的三个 Python/FastAPI 细节：
一个未解决问题：
明天 22:00 的第一步：
测试结果：
提交 hash：
```

只要前一天验收未通过，就把下一天的前 60 分钟用于修复和补测；金融一致性优先级始终高于增加新页面或新接口。
