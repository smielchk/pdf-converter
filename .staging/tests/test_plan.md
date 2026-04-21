# 测试计划 (Test Plan): pdf-convert

## 0. 元信息
- **项目**: pdf-converter
- **版本**: v1.0.0 MVP
- **PRD**: `docs/specs/prd-pdf-convert.md` (F1-F8 全部功能模块)
- **日期**: 2026-04-21
- **QA**: (QA Agent 生成)
- **架构类型**: B/S (FastAPI + React)
- **数据库**: MySQL (代码中引用 aiomysql/pymysql)，本地运行时使用 SQLite 降级

## 1. 需求与用例映射 (Traceability Matrix)

| TC ID | 标题 | 关联需求 | 关联 AC | 优先级 | 类型 |
|-------|------|----------|---------|--------|------|
| TC_001 | PDF→DOCX 单文件完整转换流程 | F2-01, F1-01 | AC-01, AC-03 | P0 | 正向 |
| TC_002 | PDF→PPTX 单文件完整转换流程 | F2-02, F1-01 | AC-02, AC-03 | P0 | 正向 |
| TC_003 | 拖拽上传 PDF 文件 | F1-01 | AC-03 | P0 | 正向 |
| TC_004 | 点击上传 PDF 文件 | F1-02 | AC-03 | P0 | 正向 |
| TC_005 | 上传非 PDF 文件被拒绝 | F1-03 | AC-05 | P0 | 反向 |
| TC_006 | 上传超过 50MB 文件被拒绝 | F1-03 | AC-05 | P0 | 反向 |
| TC_007 | 批量上传 5 个 PDF 并分别选格式转换 | F7-01, F7-02 | AC-04 | P0 | 正向 |
| TC_008 | 批量超过 10 个文件被限制 | F7-05 | AC-04 | P0 | 边界 |
| TC_009 | 上传后预览 PDF 内容 | F4-01 | AC-08 | P1 | 正向 |
| TC_010 | 转换进度 WebSocket 实时推送 | F3-01, F3-03 | AC-07 | P1 | 正向 |
| TC_011 | 转换历史列表展示与重新下载 | F6-01, F6-02 | AC-09 | P1 | 正向 |
| TC_012 | 通过 API 提交转换任务 | F8-01 | AC-10 | P1 | 正向 |
| TC_013 | 通过 API 查询任务状态 | F8-02 | AC-10 | P1 | 正向 |
| TC_014 | 通过 API 下载转换结果 | F8-03 | AC-10 | P1 | 正向 |
| TC_015 | API 错误响应格式规范 | F8-07 | AC-10 | P1 | 反向 |
| TC_016 | 文件校验 — Magic Bytes 验证 | F1-03 | AC-05 | P0 | 安全 |
| TC_017 | 路径穿越防护 | 安全要求 | 安全要求 | P0 | 安全 |
| TC_018 | 转换后文件可用 Word/PPT 打开 | F2-01, F2-02 | AC-01, AC-02 | P0 | 正向 |
| TC_019 | 不需要登录即可使用 | US-07 | AC-06 | P0 | 正向 |
| TC_020 | 健康检查端点 | 可用性要求 | 部署验收 | P1 | 正向 |

## 2. 测试用例详情

### TC_001: PDF→DOCX 单文件完整转换流程
- **关联需求**: F2-01, F1-01
- **关联 AC**: AC-01, AC-03
- **前置条件**: 后端服务运行，前端可用
- **测试步骤**:
  1. 打开首页
  2. 上传一个包含文本和图片的 PDF 文件（<10 页）
  3. 选择目标格式为 Word (docx)
  4. 点击"开始转换"
  5. 等待转换完成
  6. 点击下载
- **预期结果**: 下载的 .docx 文件可正常打开，段落结构、标题、图片基本还原
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_002: PDF→PPTX 单文件完整转换流程
- **关联需求**: F2-02, F1-01
- **关联 AC**: AC-02, AC-03
- **前置条件**: 后端服务运行，前端可用
- **测试步骤**:
  1. 打开首页
  2. 上传一个 PDF 文件（<10 页）
  3. 选择目标格式为 PPT (pptx)
  4. 点击"开始转换"
  5. 等待转换完成
  6. 点击下载
- **预期结果**: 下载的 .pptx 文件可正常打开，每页对应一张幻灯片，页面内容完整呈现
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_003: 拖拽上传 PDF 文件
- **关联需求**: F1-01
- **关联 AC**: AC-03
- **前置条件**: 首页已打开
- **测试步骤**:
  1. 拖拽一个 PDF 文件到上传区域
  2. 松开鼠标
- **预期结果**: 文件出现在文件列表中，显示文件名和大小
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_004: 点击上传 PDF 文件
- **关联需求**: F1-02
- **关联 AC**: AC-03
- **前置条件**: 首页已打开
- **测试步骤**:
  1. 点击上传区域
  2. 在文件选择器中选择一个 PDF 文件
- **预期结果**: 文件出现在文件列表中
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_005: 上传非 PDF 文件被拒绝
- **关联需求**: F1-03
- **关联 AC**: AC-05
- **前置条件**: 首页已打开
- **测试步骤**:
  1. 选择一个 .txt 或 .exe 文件上传
- **预期结果**: 显示明确的错误提示"仅支持 PDF 文件"
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_006: 上传超过 50MB 文件被拒绝
- **关联需求**: F1-03
- **关联 AC**: AC-05
- **前置条件**: 首页已打开
- **测试步骤**:
  1. 尝试上传一个 >50MB 的文件
- **预期结果**: 显示明确的错误提示"文件大小超过限制（最大 50MB）"
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_007: 批量上传 5 个 PDF 并分别选格式转换
- **关联需求**: F7-01, F7-02
- **关联 AC**: AC-04
- **前置条件**: 后端服务运行
- **测试步骤**:
  1. 上传 5 个不同的 PDF 文件
  2. 为每个文件独立选择目标格式
  3. 点击"开始转换"
  4. 等待全部完成
  5. 逐个下载和 ZIP 打包下载
- **预期结果**: 5 个文件全部转换成功，可逐个下载或打包下载
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_008: 批量超过 10 个文件被限制
- **关联需求**: F7-05
- **关联 AC**: AC-04
- **前置条件**: 首页已打开
- **测试步骤**:
  1. 尝试添加 11 个 PDF 文件
- **预期结果**: 显示"最多支持 10 个文件"的提示，第 11 个文件不被添加
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_009: 上传后预览 PDF 内容
- **关联需求**: F4-01
- **关联 AC**: AC-08
- **前置条件**: 首页已打开
- **测试步骤**:
  1. 上传一个 PDF 文件
  2. 点击"预览"按钮
- **预期结果**: 弹出预览窗口，可翻页浏览 PDF 内容
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_010: 转换进度 WebSocket 实时推送
- **关联需求**: F3-01, F3-03
- **关联 AC**: AC-07
- **前置条件**: 后端服务运行，支持 WebSocket
- **测试步骤**:
  1. 提交一个 PDF 转换任务
  2. 观察 WebSocket 消息
- **预期结果**: 接收到进度更新消息，包含 task_id、progress (0-100)、stage、message
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_011: 转换历史列表展示与重新下载
- **关联需求**: F6-01, F6-02
- **关联 AC**: AC-09
- **前置条件**: 已完成至少一个转换任务
- **测试步骤**:
  1. 导航到历史页面
  2. 查看历史列表
  3. 点击"重新下载"
- **预期结果**: 历史记录正确展示，可重新下载仍在有效期内的文件
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_012-TC_014: API 接口测试
- **关联需求**: F8-01, F8-02, F8-03
- **关联 AC**: AC-10
- **前置条件**: 后端服务运行
- **测试步骤**:
  1. POST /api/v1/convert 提交转换
  2. GET /api/v1/tasks/{id} 查询状态
  3. GET /api/v1/tasks/{id}/download 下载结果
- **预期结果**: API 响应符合设计文档规范
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_015: API 错误响应格式
- **关联需求**: F8-07
- **关联 AC**: AC-10
- **前置条件**: 后端服务运行
- **测试步骤**:
  1. 发送无效请求（如上传非 PDF 文件到 /api/v1/convert）
- **预期结果**: 返回统一错误格式 `{ error: { code, message, details } }`
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_016: 文件校验 Magic Bytes 验证
- **关联需求**: F1-03 (安全要求)
- **关联 AC**: AC-05
- **前置条件**: 后端服务运行
- **测试步骤**:
  1. 将一个 .txt 文件改名为 .pdf 后上传
- **预期结果**: 后端拒绝上传，返回 INVALID_FILE_TYPE 错误
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_017: 路径穿越防护
- **关联需求**: 安全要求
- **关联 AC**: 安全要求
- **前置条件**: 后端服务运行
- **测试步骤**:
  1. 尝试通过 API 下载路径穿越文件（如 /api/v1/tasks/../../etc/passwd）
- **预期结果**: 返回 404 或 400，不暴露系统文件
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_018: 转换后文件可用 Word/PPT 打开
- **关联需求**: F2-01, F2-02
- **关联 AC**: AC-01, AC-02
- **前置条件**: 转换完成
- **测试步骤**:
  1. 验证 DOCX 文件的文件头（PK zip magic bytes）
  2. 验证 PPTX 文件的文件头（PK zip magic bytes）
- **预期结果**: 输出文件是有效的 ZIP/Office Open XML 格式
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_019: 不需要登录即可使用
- **关联需求**: US-07
- **关联 AC**: AC-06
- **前置条件**: 后端服务运行
- **测试步骤**:
  1. 不带任何认证信息访问 API
  2. 上传并转换 PDF
- **预期结果**: 所有核心功能无需认证即可使用
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### TC_020: 健康检查端点
- **关联需求**: 可用性要求
- **关联 AC**: 部署验收
- **前置条件**: 后端服务运行
- **测试步骤**:
  1. GET /api/v1/health
- **预期结果**: 返回 `{ status: "ok", version: "1.0.0" }`
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

## 3. 回归范围

> **Standard 模式**: 本节标记为 **N/A**。

## 4. 测试环境
- **运行时**: Python 3.11 / Node 22
- **数据库**: SQLite (本地降级，代码引用 MySQL 但 Docker 不可用)
- **后端**: FastAPI + Uvicorn, 依赖 pdf2docx + python-pptx + PyMuPDF
- **前端**: React 18 + TypeScript + Vite + Zustand
- **依赖服务**: 无（Docker 不可用，Redis/Object-Storage 不可用 → BLOCKED）
- **浏览器**: Playwright (headless Chromium)

## 5. 运行时测试用例 (Python B/S 项目 — 强制执行)

> M 级审查：覆盖核心路径 R1.1-R1.3, R1.7 + R2.1/R2.2

### RT_TC_001: 健康检查
- **关联 AC**: 部署验收
- **关联 REQ**: 可用性要求
- **前置条件**: 后端服务已启动
- **优先级**: P0
- **类型**: 正向

**输入构造**:
```bash
curl -s http://localhost:${BACKEND_PORT}/api/v1/health
```

**预期输出**:
- 状态码: 200
- 响应体包含 `status: "ok"`

**实际结果**: (执行后填写)
**结论**: PASS / FAIL / BLOCKED

### RT_TC_002: 上传 PDF 并转换为 DOCX
- **关联 AC**: AC-01, AC-03
- **关联 REQ**: F2-01, F1-01
- **前置条件**: 后端服务已启动，测试 PDF 文件就绪
- **优先级**: P0
- **类型**: 正向

**输入构造**:
```bash
curl -s -X POST http://localhost:${BACKEND_PORT}/api/v1/convert \
  -F "file=@test_sample.pdf" \
  -F "target_format=docx"
```

**预期输出**:
- 状态码: 201
- 响应体包含 task.id, task.status="pending", task.target_format="docx"

**实际结果**: (执行后填写)
**结论**: PASS / FAIL / BLOCKED

### RT_TC_003: 上传 PDF 并转换为 PPTX
- **关联 AC**: AC-02, AC-03
- **关联 REQ**: F2-02, F1-01
- **前置条件**: 后端服务已启动，测试 PDF 文件就绪
- **优先级**: P0
- **类型**: 正向

**输入构造**:
```bash
curl -s -X POST http://localhost:${BACKEND_PORT}/api/v1/convert \
  -F "file=@test_sample.pdf" \
  -F "target_format=pptx"
```

**预期输出**:
- 状态码: 201
- 响应体包含 task.id, task.target_format="pptx"

**实际结果**: (执行后填写)
**结论**: PASS / FAIL / BLOCKED

### RT_TC_004: 查询任务状态
- **关联 AC**: AC-10
- **关联 REQ**: F8-02
- **前置条件**: 已提交转换任务
- **优先级**: P0
- **类型**: 正向

**输入构造**:
```bash
TASK_ID=<从 RT_TC_002/003 获取>
curl -s http://localhost:${BACKEND_PORT}/api/v1/tasks/${TASK_ID}
```

**预期输出**:
- 状态码: 200
- 响应体包含 task.status (pending/processing/completed/failed)

**实际结果**: (执行后填写)
**结论**: PASS / FAIL / BLOCKED

### RT_TC_005: 下载转换结果
- **关联 AC**: AC-01, AC-02, AC-10
- **关联 REQ**: F8-03
- **前置条件**: 转换任务已完成 (status=completed)
- **优先级**: P0
- **类型**: 正向

**输入构造**:
```bash
TASK_ID=<已完成的任务 ID>
curl -s -o output.docx http://localhost:${BACKEND_PORT}/api/v1/tasks/${TASK_ID}/download
file output.docx  # 验证文件类型
```

**预期输出**:
- 状态码: 200
- Content-Type 为 Office Open XML 类型
- 文件头为 PK (ZIP 格式)

**实际结果**: (执行后填写)
**结论**: PASS / FAIL / BLOCKED

### RT_TC_006: 上传非 PDF 文件被拒绝
- **关联 AC**: AC-05
- **关联 REQ**: F1-03
- **前置条件**: 后端服务已启动
- **优先级**: P0
- **类型**: 反向

**输入构造**:
```bash
# 创建一个假的 .pdf 文件（实际是文本）
echo "not a pdf" > fake.pdf
curl -s -X POST http://localhost:${BACKEND_PORT}/api/v1/convert \
  -F "file=@fake.pdf" \
  -F "target_format=docx"
```

**预期输出**:
- 状态码: 400
- 错误码包含 INVALID_FILE_TYPE 或 VALIDATION_ERROR

**实际结果**: (执行后填写)
**结论**: PASS / FAIL / BLOCKED

### RT_TC_007: API 错误格式一致性
- **关联 AC**: AC-10
- **关联 REQ**: F8-07
- **前置条件**: 后端服务已启动
- **优先级**: P1
- **类型**: 正向

**输入构造**:
```bash
curl -s http://localhost:${BACKEND_PORT}/api/v1/tasks/non-existent-id
```

**预期输出**:
- 状态码: 404
- 响应体格式: `{ error: { code, message, details } }`

**实际结果**: (执行后填写)
**结论**: PASS / FAIL / BLOCKED

### RT_TC_008: 无认证访问核心 API
- **关联 AC**: AC-06
- **关联 REQ**: US-07
- **前置条件**: 后端服务已启动
- **优先级**: P0
- **类型**: 正向

**输入构造**:
```bash
curl -s http://localhost:${BACKEND_PORT}/api/v1/health
curl -s http://localhost:${BACKEND_PORT}/api/v1/tasks
```

**预期输出**:
- 状态码: 200（无需 Authorization header）

**实际结果**: (执行后填写)
**结论**: PASS / FAIL / BLOCKED

---

## 6. 用例执行汇总

> 执行完成后填写此汇总表。

| 用例 ID | 场景 | 优先级 | 关联 AC | 状态 | 偏差说明 |
|---------|------|--------|---------|------|---------|
| RT_TC_001 | 健康检查 | P0 | 部署验收 | — | — |
| RT_TC_002 | PDF→DOCX 转换 | P0 | AC-01, AC-03 | — | — |
| RT_TC_003 | PDF→PPTX 转换 | P0 | AC-02, AC-03 | — | — |
| RT_TC_004 | 查询任务状态 | P0 | AC-10 | — | — |
| RT_TC_005 | 下载转换结果 | P0 | AC-01, AC-02, AC-10 | — | — |
| RT_TC_006 | 非 PDF 文件被拒 | P0 | AC-05 | — | — |
| RT_TC_007 | API 错误格式 | P1 | AC-10 | — | — |
| RT_TC_008 | 无认证访问 | P0 | AC-06 | — | — |

- **总计**: 8 用例, PASS: —, FAIL: —, BLOCKED: —

## 7. QA 独立测试用例（六维度）

### 维度覆盖总览

| 维度 | 缩写 | 优先级 | 用例数 | 状态 |
|------|------|--------|--------|------|
| 功能正确性 | FCT | P0 | 6 | ✅ |
| 边界与异常 | BND | P0 | 5 | ✅ |
| 安全性 | SEC | P0 | 4 | ✅ |
| 性能与负载 | PERF | P1 | 2 | ⏳ BLOCKED (hey 可能未安装) |
| 可靠性与容错 | REL | P1 | 3 | ✅ |
| 数据完整性 | DAT | P1 | 3 | ✅ |

### 用例详情

#### QA_FCT_001: POST /api/v1/convert 提交 DOCX 转换
- **维度**: FCT
- **关联 REQ**: F8-01, F2-01
- **关联 AC**: AC-01, AC-10
- **优先级**: P0
- **前置条件**: 后端服务运行，测试 PDF 就绪
- **测试步骤**:
  1. POST /api/v1/convert, file=test_sample.pdf, target_format=docx
  2. 验证响应状态码 201
  3. 验证响应体包含 task.id, status="pending"
- **预期结果**: 任务创建成功，返回 task ID
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_FCT_002: POST /api/v1/convert 提交 PPTX 转换
- **维度**: FCT
- **关联 REQ**: F8-01, F2-02
- **关联 AC**: AC-02, AC-10
- **优先级**: P0
- **前置条件**: 后端服务运行
- **测试步骤**:
  1. POST /api/v1/convert, file=test_sample.pdf, target_format=pptx
  2. 验证响应 201，target_format="pptx"
- **预期结果**: 任务创建成功
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_FCT_003: GET /api/v1/tasks/{id} 查询任务
- **维度**: FCT
- **关联 REQ**: F8-02
- **关联 AC**: AC-10
- **优先级**: P0
- **测试步骤**:
  1. 查询已创建的任务
  2. 验证返回完整任务信息
- **预期结果**: 200, 包含 status, progress, target_format
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_FCT_004: GET /api/v1/tasks 任务列表
- **维度**: FCT
- **关联 REQ**: F8-04
- **关联 AC**: AC-09
- **优先级**: P1
- **测试步骤**:
  1. GET /api/v1/tasks
  2. 验证返回任务列表
- **预期结果**: 200, tasks 数组, total 计数
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_FCT_005: 前端 DropZone 组件渲染与拖拽
- **维度**: FCT
- **关联 REQ**: F1-01
- **关联 AC**: AC-03
- **优先级**: P0
- **测试步骤**:
  1. 渲染 HomePage
  2. 验证 DropZone 组件存在
  3. 验证拖拽事件处理
- **预期结果**: 组件正常渲染，拖拽事件可触发
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_FCT_006: 前端文件列表与格式选择
- **维度**: FCT
- **关联 REQ**: F7-02, F1-05
- **关联 AC**: AC-04
- **优先级**: P0
- **测试步骤**:
  1. 添加文件到 upload store
  2. 验证 FileList 渲染
  3. 验证 FormatSelector 可切换格式
- **预期结果**: 文件列表正确显示，格式可切换
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_BND_001: 缺少 file 参数
- **维度**: BND
- **关联 REQ**: F8-01
- **关联 AC**: AC-10
- **优先级**: P0
- **测试步骤**:
  1. POST /api/v1/convert 不带 file
- **预期结果**: 422 (FastAPI 验证错误)
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_BND_002: 缺少 target_format 参数
- **维度**: BND
- **关联 REQ**: F8-01
- **关联 AC**: AC-10
- **优先级**: P0
- **测试步骤**:
  1. POST /api/v1/convert 带 file 但不带 target_format
- **预期结果**: 422
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_BND_003: target_format 无效值
- **维度**: BND
- **关联 REQ**: F8-01
- **关联 AC**: AC-10
- **优先级**: P0
- **测试步骤**:
  1. POST /api/v1/convert, target_format="xlsx"
- **预期结果**: 422，错误提示仅支持 docx/pptx
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_BND_004: 查询不存在的任务
- **维度**: BND
- **关联 REQ**: F8-02
- **关联 AC**: AC-10
- **优先级**: P0
- **测试步骤**:
  1. GET /api/v1/tasks/non-existent-uuid
- **预期结果**: 404, TASK_NOT_FOUND
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_BND_005: 前端批量上传上限 10 个文件
- **维度**: BND
- **关联 REQ**: F7-05
- **关联 AC**: AC-04
- **优先级**: P0
- **测试步骤**:
  1. 创建 11 个 mock File 对象
  2. 调用 uploadStore.addFiles()
- **预期结果**: 第 11 个文件被拒绝，显示提示信息
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_SEC_001: 文件类型 Magic Bytes 验证
- **维度**: SEC
- **关联 REQ**: 安全要求
- **关联 AC**: AC-05
- **优先级**: P0
- **测试步骤**:
  1. 将 .txt 文件重命名为 .pdf 上传
- **预期结果**: 后端拒绝，400 INVALID_FILE_TYPE
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_SEC_002: 路径穿越攻击
- **维度**: SEC
- **关联 REQ**: 安全要求
- **关联 AC**: 安全要求
- **优先级**: P0
- **测试步骤**:
  1. GET /api/v1/tasks/../../etc/passwd/download
  2. GET /api/v1/tasks/..%2F..%2Fetc%2Fpasswd/download
- **预期结果**: 404/400，不暴露系统文件
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_SEC_003: Bandit 安全扫描
- **维度**: SEC
- **关联 REQ**: 安全要求
- **关联 AC**: 安全要求
- **优先级**: P0
- **测试步骤**:
  1. 运行 `bandit -r backend/app/`
- **预期结果**: 无 HIGH/CRITICAL 级别漏洞
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_SEC_004: CORS 配置检查
- **维度**: SEC
- **关联 REQ**: 安全要求
- **关联 AC**: 安全要求
- **优先级**: P1
- **测试步骤**:
  1. 发送跨域 OPTIONS 请求
  2. 检查 CORS 头部
- **预期结果**: CORS 配置合理，不使用通配符 `*`
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_PERF_001: API 响应时间 < 200ms (非转换类)
- **维度**: PERF
- **关联 REQ**: 非功能需求
- **关联 AC**: AC-15
- **优先级**: P1
- **性能阈值**: < 200ms
- **测试步骤**:
  1. hey -n 50 -c 5 http://localhost:${BACKEND_PORT}/api/v1/health
- **预期结果**: P95 < 200ms
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_PERF_002: 并发上传不崩溃
- **维度**: PERF
- **关联 REQ**: 非功能需求
- **关联 AC**: AC-15
- **优先级**: P1
- **性能阈值**: 服务不崩溃
- **测试步骤**:
  1. 并发发送 10 个上传请求
- **预期结果**: 所有请求正常响应（可能排队），服务不崩溃
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_REL_001: 转换失败后错误信息清晰
- **维度**: REL
- **关联 REQ**: 可用性要求
- **关联 AC**: AC-17
- **优先级**: P1
- **测试步骤**:
  1. 上传一个损坏的 PDF 文件
  2. 等待转换
- **预期结果**: 任务状态变为 failed，error_message 有明确描述
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_REL_002: 服务重启后历史任务可查询
- **维度**: REL
- **关联 REQ**: F6-01
- **关联 AC**: AC-09
- **优先级**: P1
- **测试步骤**:
  1. 创建任务
  2. 重启服务
  3. 查询任务列表
- **预期结果**: 历史任务仍然存在（SQLite 持久化）
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_REL_003: 前端 WebSocket 断线重连
- **维度**: REL
- **关联 REQ**: F3-03
- **关联 AC**: AC-07
- **优先级**: P1
- **测试步骤**:
  1. 建立 WebSocket 连接
  2. 模拟断线
  3. 验证自动重连机制
- **预期结果**: 断线后自动重连，进度更新恢复
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_DAT_001: 转换完成后文件可下载且有效
- **维度**: DAT
- **关联 REQ**: F5-01, F2-01
- **关联 AC**: AC-01, AC-02
- **优先级**: P0
- **测试步骤**:
  1. 完成 DOCX 转换
  2. 下载文件
  3. 验证文件头 (PK magic bytes)
  4. 验证文件大小 > 0
- **预期结果**: 文件是有效的 ZIP/Office 格式
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_DAT_002: 任务数据完整性
- **维度**: DAT
- **关联 REQ**: 数据模型
- **关联 AC**: AC-09
- **优先级**: P1
- **测试步骤**:
  1. 创建任务 → 查询任务 → 验证字段完整
  2. 验证 id, status, progress, created_at 等字段正确
- **预期结果**: 所有字段值与预期一致
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

#### QA_DAT_003: 文件存储隔离
- **维度**: DAT
- **关联 REQ**: 安全要求（文件隔离）
- **关联 AC**: 安全要求
- **优先级**: P1
- **测试步骤**:
  1. 创建两个任务
  2. 验证文件存储在不同目录
- **预期结果**: 每个任务的文件存储在独立 task_id 目录下
- **实际结果**: (测试后填写)
- **结论**: PASS / FAIL / BLOCKED

### QA 测试执行汇总

| 维度 | 用例数 | PASS | FAIL | BLOCKED | 通过率 |
|------|--------|------|------|---------|--------|
| FCT | 6 | — | — | — | — |
| BND | 5 | — | — | — | — |
| SEC | 4 | — | — | — | — |
| PERF | 2 | — | — | — | — |
| REL | 3 | — | — | — | — |
| DAT | 3 | — | — | — | — |
| **合计** | **23** | **—** | **—** | **—** | **—** |

## 8. Coder 已有测试覆盖分析

> 扫描 `${SRC}/tests/` 识别未覆盖场景。

**Coder 已有测试文件**:
- `test_convert_api.py` — 转换 API 测试
- `test_download_api.py` — 下载 API 测试
- `test_engines.py` — 转换引擎测试
- `test_file_service.py` — 文件服务测试
- `test_security.py` — 安全测试
- `test_tasks_api.py` — 任务查询 API 测试
- `test_websocket.py` — WebSocket 测试

**未覆盖场景** (QA 补充):
- 前端组件测试 (全部)
- E2E 全链路测试
- Magic Bytes 文件验证
- 路径穿越防护
- CORS 配置验证
- 前端批量上限验证
- API 错误格式一致性
- 前端状态管理测试
- 前端 WebSocket 断线重连
- 文件存储隔离验证
