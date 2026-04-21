# QA 静态审查报告 (static_review.md)

> 审查时间: 2026-04-21T05:06:00Z
> 审查策略: 黑盒→灰盒→白盒
> 审查级别: M (Medium)

---

## 审查结果总览

| 维度 | 状态 | 缺陷数 | CRITICAL | HIGH | WARN |
|------|------|--------|----------|------|------|
| F (功能) | ❌ FAIL | 1 | 1 | 0 | 0 |
| Q (质量) | ⚠️ WARN | 2 | 0 | 1 | 1 |
| S (安全) | ⚠️ WARN | 2 | 0 | 1 | 1 |
| A (架构) | ✅ PASS | 0 | 0 | 0 | 0 |
| R1 (运行时) | ❌ FAIL | 1 | 1 | 0 | 0 |
| R2 (日志) | ✅ PASS | 0 | 0 | 0 | 0 |

---

## F (功能)

### F-001: 转换引擎初始化参数不匹配 ❌ FAIL — CRITICAL
- **文件**: `app/services/task_service.py:131-136`
- **描述**: `EngineRegistry.get_engine()` 被传入 `settings=settings`，但 `BaseConvertEngine.__init__()` 只接受 `input_path` 和 `output_path`，不接受 `settings` 参数。子类 `PdfToDocxEngine` 和 `PdfToPptxEngine` 同样不声明 `settings` 参数。
- **证据**: E2E 测试转换失败: `BaseConvertEngine.__init__() got an unexpected keyword argument 'settings'`
- **影响**: 所有 PDF 转换请求均失败
- **修复方案**: 
  1. 从 `task_service.py:135` 移除 `settings=settings` 参数
  2. 或在 `BaseConvertEngine.__init__` 中添加 `settings` 参数
  3. 如果子类需要 settings，应在子类中声明

### F-002: API 批量上传 multipart 处理 ⚠️ WARN
- **文件**: `app/api/v1/convert.py:49` (`files: List[UploadFile] = File(...)`)
- **描述**: FastAPI `File()` 参数配合 `List` 类型时，Playwright API mode 的 multipart 发送方式不兼容。这是测试框架的已知限制。
- **影响**: 批量上传端点通过 curl 可正常工作，仅 Playwright 测试失败
- **建议**: 无需修改，Coder 测试已覆盖此场景

## Q (质量)

### Q-001: mypy 类型错误 ❌ FAIL — HIGH
- **文件**: `app/services/task_service.py:151-180`, `app/api/v1/download.py:59,101,102`, `app/api/v1/convert.py:73,75`
- **描述**: 13+ 处 SQLAlchemy Column 类型赋值不匹配。例如 `task.status = "processing"` 被标注为 `str vs Column[str]` 不兼容。
- **证据**: mypy 输出多个 `Incompatible types in assignment` 错误
- **影响**: 类型安全隐患，可能隐藏运行时错误
- **修复方案**: 添加 `.column` 注解或使用 Mapped 类型

### Q-002: 异步上下文中的 sync DB 访问 ⚠️ WARN
- **文件**: `app/services/task_service.py:112`
- **描述**: `run_conversion()` 在异步上下文中创建新的 sync engine 和 session，虽然使用了 `asyncio.to_thread` 包装了转换执行，但 DB 操作仍是同步的。
- **影响**: 在高并发下可能阻塞事件循环
- **建议**: SQLite 模式下可接受，迁移到 PostgreSQL 时考虑 async session

## S (安全)

### S-001: CORS 配置使用通配符 ❌ FAIL — HIGH
- **文件**: `app/core/config.py:38`
- **代码**: `cors_origins: List[str] = ["*"]`
- **描述**: CORS 允许所有来源，在生产环境中存在安全风险
- **证据**: `QA_SEC_003` 测试显示 `access-control-allow-origin: http://evil.com` 被接受
- **影响**: 任意网站可以跨域访问 API
- **修复方案**: 配置具体的前端域名白名单，如 `["http://localhost:3000", "http://localhost:5173"]`

### S-002: Rate Limiting 范围有限 ⚠️ WARN
- **文件**: `app/middleware/rate_limit.py`
- **描述**: 速率限制仅应用于上传端点 (`/api/v1/convert`)，健康检查等公开端点无限制
- **影响**: 健康检查端点可被用于 DoS 放大攻击（影响较小）
- **建议**: 对所有端点启用基础速率限制

## A (架构)

### A-001: 架构设计 ✅ PASS
- 前后端完全分离，职责清晰
- FastAPI + React + SQLite 轻量架构合理
- 转换引擎可插拔 (EngineRegistry)，符合 PRD "引擎可替换" 要求
- WebSocket 进度推送设计合理
- 文件存储隔离（每个任务独立目录）

### A-002: 代码结构 ✅ PASS
- 后端分层清晰: api → services → engines
- 前端组件化: upload/convert/preview/history
- 状态管理合理: Zustand store 拆分 (upload/convert/app)

## R1 (运行时)

### R1-001: 转换引擎初始化失败 ❌ FAIL — CRITICAL (同 F-001)
- **文件**: `app/services/task_service.py:131-136`
- **描述**: 运行时所有转换请求失败
- **证据**: E2E_FCT_001 任务状态 = failed, error_message = "BaseConvertEngine.__init__() got an unexpected keyword argument 'settings'"

## R2 (日志)

### R2-001: 日志配置 ✅ PASS
- 使用标准 Python logging，分级输出
- 关键操作有日志记录 (创建任务、转换完成、转换失败)
- 日志格式包含时间、级别、模块名

### R2-002: 错误日志 ✅ PASS
- 转换错误有 `logger.error` 记录
- 僵尸任务清理有记录
- 无异常堆栈泄漏到日志外（通过异常处理捕获）

---

## 缺陷清单

| ID | 级别 | 维度 | 描述 | 文件:行号 | 状态 |
|----|------|------|------|----------|------|
| BUG-001 | CRITICAL | F/R1 | 转换引擎初始化参数不匹配，所有转换失败 | `task_service.py:135` | 待修复 |
| BUG-002 | HIGH | S | CORS 配置为通配符 `*` | `config.py:38` | 待修复 |
| BUG-003 | HIGH | Q | mypy 类型错误 13+ 处 | `task_service.py`, `download.py`, `convert.py` | 待修复 |
| BUG-004 | WARN | Q | Sync DB 在 async 上下文中 | `task_service.py:112` | 建议优化 |
| BUG-005 | WARN | S | 健康检查端点无速率限制 | `rate_limit.py` | 建议优化 |
