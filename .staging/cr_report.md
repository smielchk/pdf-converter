# 代码评审报告 — pdf-converter

> 评审人: Architect Agent  
> 日期: 2026-04-16  
> 基于: architecture_design.md v1.0.0, PRD v1.0.0-draft

---

## 1. 总体评估

**代码质量评分: 7.5 / 10**

代码整体质量良好，架构设计清晰，模块划分合理。后端 FastAPI 实现较为规范，前端 React + Zustand + Tailwind 技术栈运用得当。但存在若干需要修复的关键和重要问题，主要集中在以下方面：

- 后端缺少 2 个 API 端点（batch-download、thumbnail）
- 转换任务中的 `__pending__` 目录命名存在竞态风险
- `ConversionError` 类在两处重复定义
- 前端 PDF 预览组件（PdfPreview）已实现但未被使用
- 前端缺少 `useFileUpload` / `useConvert` / `useDownload` hooks
- `convert.py` 中 task_id 生成逻辑存在数据不一致风险

---

## 2. 关键问题 (Critical) — 必须修复

### C-01: 缺少 batch-download 和 thumbnail API 端点

- **文件**: `backend/app/api/v1/` (router.py, download.py)
- **描述**: 架构设计文档定义了 9 个 API 端点，但代码中只实现了 7 个。缺少:
  - `GET /api/v1/tasks/batch-download` — 批量打包下载
  - `GET /api/v1/tasks/{task_id}/thumbnail` — 缩略图获取
- **影响**: 前端 `ResultPanel.tsx` 中调用了 `getBatchDownloadUrl()` 和 `getThumbnailUrl()`（convertService.ts），但这些端点不存在会导致 404 错误。PRD P0 需求 F5-02（打包下载）无法满足。
- **修复方案**: 在 `backend/app/api/v1/download.py` 中添加这两个端点:
  ```python
  @router.get("/batch-download")
  def batch_download(task_ids: str = Query(...)):
      # 使用 zipfile 创建 ZIP，返回 StreamingResponse
      
  @router.get("/{task_id}/thumbnail")
  def get_thumbnail(task_id: str):
      # 返回 thumbnails/{task_id}.png 或实时生成
  ```

### C-02: convert.py 中 task_id 生成与数据库不一致

- **文件**: `backend/app/api/v1/convert.py` (行 55-70)
- **描述**: 先调用 `file_service.save_upload(file, task_id="__pending__")` 保存文件，再生成 `task_id = uuid.uuid4().hex`，然后重命名目录。但 `task_service.create_task()` 中也生成了自己的 `uuid.uuid4().hex` 作为主键（`models/task.py` 行 24），两个 task_id 不同。`asyncio.create_task(task_service.run_conversion(task.id))` 使用的是 task_service 生成的 id，而文件实际保存在 convert.py 生成的 id 目录下。
- **影响**: 转换任务会找不到上传文件，导致所有转换失败。
- **修复方案**: 先生成 task_id，再保存文件，再创建数据库记录，确保三者使用同一个 ID:
  ```python
  task_id = uuid.uuid4().hex
  meta = await file_service.save_upload(file, task_id=task_id)
  task = task_service.create_task(
      id=task_id,  # 使用同一个 ID
      original_filename=file.filename or "upload.pdf",
      original_file_path=meta["path"],
      ...
  )
  asyncio.create_task(task_service.run_conversion(task.id))
  ```

### C-03: `ConversionError` 类重复定义

- **文件**: `backend/app/core/exceptions.py` 和 `backend/app/engines/base.py`
- **描述**: `ConversionError` 在 `app/core/exceptions.py`（继承 `AppError`）和 `app/engines/base.py`（继承 `Exception`）中各定义了一次，且接口不同。`app.core.exceptions.ConversionError` 有 `message` 和 `code` 属性；`app.engines.base.ConversionError` 也有 `message` 和 `code` 属性。`task_service.py` 中 import 的是 `app.core.exceptions.ConversionError`，而引擎代码中 raise 的是 `app.engines.base.ConversionError`。
- **影响**: 引擎抛出的 `ConversionError` 不会被 `error_handler.py` 中注册的 `app.core.exceptions.ConversionError` handler 捕获，可能走到 unhandled exception handler，返回 500 而非正确的错误码。
- **修复方案**: 只保留 `app/core/exceptions.py` 中的定义，`engines/base.py` 从 `app.core.exceptions` 导入:
  ```python
  # engines/base.py
  from app.core.exceptions import ConversionError
  ```

### C-04: `__pending__` 目录命名存在竞态条件

- **文件**: `backend/app/api/v1/convert.py` (行 48, 80)
- **描述**: 批量上传时，多个文件都先保存到 `uploads/__pending__/` 目录。如果两个并发请求同时上传，第二个请求的 `save_upload` 会在第一个请求重命名之前覆盖 `__pending__` 目录中的文件。
- **影响**: 并发上传时文件丢失或混淆。
- **修复方案**: 为每个文件生成唯一临时目录名（使用 uuid），再在保存后重命名。或者直接先生成 task_id 再保存（见 C-02 修复方案一并解决）。

---

## 3. 重要问题 (Major) — 强烈建议修复

### M-01: 数据库 URL 不一致 — aiosqlite vs sqlite

- **文件**: `docker-compose.yml` (行 15), `.env.example` (行 10), `backend/app/api/deps.py` (行 37)
- **描述**: `.env.example` 和 `docker-compose.yml` 中设置 `DATABASE_URL=sqlite+aiosqlite:///data/converter.db`，但代码实际使用 SQLAlchemy 同步引擎（`create_engine`），不支持 `aiosqlite` 驱动。`requirements.txt` 包含了 `aiosqlite` 依赖，但代码中没有任何地方使用它。
- **影响**: 数据库连接可能失败。
- **修复方案**: 统一使用 `sqlite:///data/converter.db`（同步 URL），在 `.env.example` 和 `docker-compose.yml` 中移除 `+aiosqlite`。从 `requirements.txt` 中移除 `aiosqlite` 依赖。

### M-02: `_safe_ws_progress` 使用已弃用的 `asyncio.get_event_loop()`

- **文件**: `backend/app/services/task_service.py` (行 132-137)
- **描述**: `_safe_ws_progress` 函数在线程中调用 `asyncio.get_event_loop()`，然后 `loop.create_task()`。在 Python 3.10+ 中，当没有正在运行的 event loop 时，`get_event_loop()` 会发出 DeprecationWarning。此外，从线程中通过 `call_soon_threadsafe` 调用 `create_task` 虽然可行但不够可靠。
- **影响**: 可能产生运行时警告，或在特定场景下 WebSocket 推送失败。
- **修复方案**: 使用 `asyncio.run_coroutine_threadsafe()`:
  ```python
  def _safe_ws_progress(manager, task_id, progress, stage, message):
      try:
          loop = asyncio.get_running_loop()
      except RuntimeError:
          return
      asyncio.run_coroutine_threadsafe(
          manager.send_progress(task_id, progress, stage, message),
          loop
      )
  ```
  并在 `run_conversion` 启动时保存 event loop 引用。

### M-03: task_service.run_conversion 中创建的新 engine 变量名遮蔽外层 import

- **文件**: `backend/app/services/task_service.py` (行 67)
- **描述**: `run_conversion` 方法内部 `engine = create_engine(settings.database_url)`，但在行 101 中 `engine_cls = EngineRegistry.get_engine(...)` 将转换引擎实例赋给同名变量，且在 finally 中调用 `engine.dispose()`。此时 `engine` 已被覆盖为转换引擎实例而非 SQLAlchemy engine，`dispose()` 调用会失败。
- **影响**: finally 中的 `engine.dispose()` 调用会抛出 `AttributeError`（转换引擎没有 `dispose` 方法）。
- **修复方案**: 重命名变量避免遮蔽:
  ```python
  db_engine = create_engine(settings.database_url, echo=False)
  # ... later ...
  convert_engine = EngineRegistry.get_engine(...)
  # ... in finally ...
  db_engine.dispose()
  ```

### M-04: batch endpoint 上传速率限制检查只执行一次

- **文件**: `backend/app/api/v1/convert.py` (行 78)
- **描述**: `convert_batch` 端点只调用了一次 `_check_upload_rate(request)`，但实际可能上传 10 个文件。一个请求只需一次检查即可通过，但这对服务器造成的负载远大于单文件上传。
- **修复方案**: 在 batch 端点中使用更严格的限流（如 `max_requests=2, window_seconds=60`），或在批量内部增加总体积检查。

### M-05: 前端 PdfPreview 组件未被使用

- **文件**: `frontend/src/components/preview/PdfPreview.tsx`, `frontend/src/components/preview/PreviewModal.tsx`
- **描述**: `PdfPreview.tsx` 实现了完整的 PDF.js canvas 渲染（翻页、缩放），但 `PreviewModal.tsx` 中直接使用了 `<iframe>` 显示 PDF，完全绕过了 PdfPreview 组件。`PreviewModal` 也不作为独立组件接受 isOpen/onClose props（改为从 store 读取），导致与设计文档的 Props 定义不一致。
- **影响**: (1) iframe 方式在移动端和一些浏览器上表现不佳；(2) PDF.js 组件代码是死代码；(3) 不符合设计文档规范。
- **修复方案**: 在 PreviewModal 中使用 PdfPreview 组件替代 iframe，或根据运行环境选择渲染方式（桌面端用 iframe，移动端用 canvas）。

### M-06: 前端缺少设计文档定义的 hooks

- **文件**: `frontend/src/hooks/`
- **描述**: 设计文档定义了 5 个 hooks: `useWebSocket`, `useFileUpload`, `useConvert`, `useDownload`, `useHistory`。实际只实现了 `useWebSocket` 和 `useHistory`。文件上传、转换流程控制和下载逻辑全部内联在 `ConvertButton.tsx` 组件中。
- **影响**: 违反架构设计，代码复用性差，ConvertButton 组件过于臃肿（~100 行），逻辑难以测试。
- **修复方案**: 将 ConvertButton 中的上传、转换、下载逻辑提取到独立的 hooks 中:
  - `useFileUpload.ts` — 处理上传进度
  - `useConvert.ts` — 编排上传 → WS 订阅 → 进度更新流程
  - `useDownload.ts` — 处理单文件/批量下载

### M-07: 前端缺少 DocPreview 组件

- **文件**: `frontend/src/components/preview/`
- **描述**: 设计文档定义了 `DocPreview.tsx`（DOCX/PPTX 缩略图预览），但代码中没有实现。PreviewModal 中对 docx/pptx 类型只显示了静态占位图。
- **影响**: PRD P1 需求 F4-02（DOCX 预览）和 F4-03（PPTX 预览）未实现。
- **修复方案**: 添加 DocPreview 组件，可使用 mammoth.js 将 DOCX 渲染为 HTML，或后端生成缩略图后前端显示。

### M-08: 后端缺少全局速率限制中间件

- **文件**: `backend/app/middleware/rate_limit.py`, `backend/app/main.py`
- **描述**: 设计文档要求全局 30 次/分钟/IP 的速率限制（architecture_design.md 9.3 节），但 `RateLimiter` 类仅在 `convert.py` 中以 5 次/分钟用于上传端点。未作为全局中间件或通用依赖注入。
- **影响**: 非 upload 端点无限流保护，存在 API 滥用风险。
- **修复方案**: 在 `app/main.py` 中注册全局中间件:
  ```python
  from app.middleware.rate_limit import RateLimiter
  global_limiter = RateLimiter(max_requests=30, window_seconds=60)
  # 添加为中间件或所有端点的依赖
  ```

### M-09: Docker Compose 前端容器构建方式问题

- **文件**: `docker-compose.yml` (行 33-47)
- **描述**: 前端容器使用 `target: builder` 阶段，然后通过 `command` 将 dist 目录复制到共享 volume。这种模式 (1) 违背了 Docker 镜像不可变的原则；(2) 如果 volume 中有旧数据，可能不会更新；(3) 前端容器 restart: "no" 意味着重建后需要手动清理。
- **影响**: 部署可靠性问题，`docker compose up` 重新构建后可能不会更新前端文件。
- **修复方案**: 使用 Docker Compose 的 `volumes_from` 或构建时直接 COPY dist 到 nginx 镜像，避免运行时复制:
  ```yaml
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    # 不需要 command 复制，直接用 nginx 镜像
  nginx:
    volumes:
      - frontend-dist:/usr/share/nginx/html:ro
  ```

### M-10: FileItem 中包含原始 File 对象导致内存泄漏

- **文件**: `frontend/src/types/task.ts` (行 14), `frontend/src/stores/useUploadStore.ts`
- **描述**: `FileItem` 接口中保留了 `file: File` 原始引用，意味着上传完成后 File 对象仍被 store 持有，无法被 GC 回收。对于 50MB 的 PDF 文件，批量上传 10 个可能导致 500MB 内存被锁定。
- **影响**: 长时间使用后内存泄漏，特别是在移动端。
- **修复方案**: 上传完成后清除 `FileItem` 中的 `file` 引用:
  ```typescript
  // 上传成功后
  updateFileItem(item.id, { file: null as any, status: 'uploaded', ... });
  ```
  或将 FileItem 类型中的 `file` 改为可选。

---

## 4. 次要问题 (Minor) — 建议优化

### m-01: DropZone 缺少 Design Doc 定义的 Props

- **文件**: `frontend/src/components/upload/DropZone.tsx`
- **描述**: 设计文档定义了 `DropZoneProps { onFilesAdded, disabled, maxSize, maxFiles, currentFileCount }`，实际实现只有 `disabled`，maxSize/maxFiles/currentFileCount 从 store 中直接读取。`onFilesAdded` 回调也未暴露。
- **修复**: 虽然功能正常（通过 store 交互），但建议添加剩余 props 以提高组件可复用性。

### m-02: FileItem 组件缺少 onPreview/onDownload/onFormatChange props

- **文件**: `frontend/src/components/upload/FileItem.tsx`
- **描述**: 设计文档定义的 `FileItemProps` 包含 `onRemove, onFormatChange, onPreview, onDownload` 回调。实际实现直接使用 store actions，没有通过 props 传递。这使得组件与 store 耦合，难以独立测试。
- **修复**: 添加 props 并提供默认实现（调用 store）以保持向后兼容。

### m-03: useWebSocket hook 依赖数组不完整

- **文件**: `frontend/src/hooks/useWebSocket.ts` (行 45)
- **描述**: `useEffect` 的依赖数组只有 `[taskId, enabled]`，但内部使用了 `updateTaskProgress`, `completeTask`, `failTask`, `updateFileItem`, `getFileItem` 等函数，这些函数引用可能变化。注释 `eslint-disable-line react-hooks/exhaustive-deps` 抑制了警告。
- **修复**: 使用 `useCallback` 包装内部处理函数并添加到依赖数组。

### m-04: PdfPreview 组件 pdfjs-dist worker 加载方式

- **文件**: `frontend/src/components/preview/PdfPreview.tsx` (行 18-21)
- **描述**: 使用 `new URL('pdfjs-dist/build/pdf.worker.mjs', import.meta.url).toString()` 加载 worker。如果打包工具不支持此语法，可能导致 worker 加载失败。
- **修复**: 在 `vite.config.ts` 中添加 optimizeDeps 配置，或使用 `pdfjs-dist/legacy/build/pdf` 路径。

### m-05: Footer 中"服务运行中"状态是静态的

- **文件**: `frontend/src/components/layout/Footer.tsx`
- **描述**: 服务状态始终显示绿色脉冲动画和"服务运行中"，没有实际检查后端健康状态。
- **修复**: 可通过定期调用 `GET /api/v1/health` 来反映真实状态。

### m-06: ConvertButton 中 successCount 重复递增

- **文件**: `frontend/src/components/convert/ConvertButton.tsx` (行 73, 89)
- **描述**: 在 WSService 的 `onComplete` 回调和 try 块末尾都执行了 `successCount++`，导致成功上传并转换完成的文件被计数两次。Toast 消息会显示 "N 个文件已开始转换"，数量不准确。
- **修复**: 移除 try 块末尾的 `successCount++`，只在 WS complete 回调中计数。

### m-07: 批量上传速率限制的逻辑问题

- **文件**: `backend/app/api/v1/convert.py` (行 76-78)
- **描述**: batch 端点要求文件数在 2-10 之间（`if not (2 <= len(files) <= settings.max_batch_size)`），但单个文件上传不在 batch 范围内。如果用户只想上传 1 个文件但误用 batch 端点，会得到不合理错误。这是设计如此，但应在 API 文档中明确说明。
- **修复**: API 文档中已描述 batch 限制为 2-10，此为文档建议而非代码问题。

### m-08: requirements.txt 包含未使用的 aiosqlite

- **文件**: `backend/requirements.txt` (行 9)
- **描述**: `aiosqlite>=0.20.0,<1.0.0` 被包含但代码中没有使用（见 M-01）。
- **修复**: 移除此依赖。

### m-09: Nginx 缺少安全 headers

- **文件**: `nginx/default.conf`
- **描述**: 架构设计 9.5 节要求 Nginx 添加 `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Content-Security-Policy` 等 HTTP 安全头，但 nginx 配置中没有添加。
- **修复**: 在 server 块中添加:
  ```nginx
  add_header X-Content-Type-Options nosniff;
  add_header X-Frame-Options DENY;
  add_header X-Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'";
  ```

### m-10: 缺少 `utils/` 目录下的工具文件

- **文件**: `frontend/src/utils/`
- **描述**: 设计文档定义了 `fileUtils.ts`（文件大小格式化）、`downloadUtils.ts`（单文件/ZIP 下载）、`constants.ts`（常量定义），但代码中未创建这些文件。相关逻辑分散在各个组件中。
- **修复**: 提取公共函数到 utils/ 目录下。

### m-11: historyPage 中两次相同的转换逻辑

- **文件**: `frontend/src/pages/HistoryPage.tsx` (行 24-38, 88-102)
- **描述**: `fetchHistory` 和 `loadMore` 中有完全相同的 `response.tasks.map(...)` 转换逻辑，重复代码。
- **修复**: 提取为共享函数 `mapTasksToHistoryEntries()`。

### m-12: pyproject.toml build-backend 错误

- **文件**: `backend/pyproject.toml` (行 5)
- **描述**: `build-backend = "setuptools.backends._legacy:_Backend"` 不是标准值，应为 `setuptools.build_meta`。
- **修复**: 改为 `build-backend = "setuptools.build_meta"`。

### m-13: db session 使用方式 — 未使用 context manager

- **文件**: `backend/app/api/deps.py` (行 44-51)
- **描述**: `get_db` 使用 `try/finally` 手动管理 session，但在 batch 端点中创建的 `TaskService` 使用的是同一个 db session，如果 batch 端点在中间 commit 后发生异常，后续的 session 状态可能不一致。
- **修复**: 当前实现基本可用，但建议为批量操作添加事务管理。

---

## 5. 亮点 (Highlights)

### ✅ 架构设计执行度高

目录结构、模块划分与设计文档高度一致。后端的 `app/{api,core,models,schemas,services,engines,ws,middleware}` 分层清晰，职责单一。

### ✅ 安全设计良好

- 文件上传实现了三层校验（扩展名 → Content-Type → Magic Bytes）
- `secure_filename()` 函数正确防止路径穿越
- 分块读取文件并实时检查大小限制
- 文件验证失败后正确清理部分写入的文件

### ✅ WebSocket 实现规范

- 按 taskId 分组管理连接
- `asyncio.Lock` 保证并发安全
- 客户端心跳保活（ping/pong）
- 断线自动重连（指数退避: 2s, 4s, 8s）

### ✅ 前端状态管理设计合理

- 三个 Zustand store 分工明确（App / Upload / Convert）
- `useUploadStore.addFiles()` 内置了类型校验、大小校验、重复检查、数量限制
- Toast 通知系统实现了自动消失

### ✅ 转换引擎可插拔设计

- `BaseConvertEngine` 抽象基类 + `EngineRegistry` 注册表模式
- 新增格式只需实现新引擎类并注册

### ✅ 部署配置完整

- 多阶段 Docker 构建（前后端）
- Nginx 统一反向代理（API + WebSocket + 静态文件）
- Gzip 压缩、缓存策略配置合理
- Makefile 提供了便捷的开发命令
- Docker Compose 包含健康检查
- 非特权用户运行

### ✅ SQLAlchemy 模型完整

字段定义与设计文档完全一致，包含所有 CHECK 约束和索引。`to_dict()` 方法提供了 `download_url` 计算属性。

### ✅ 定时清理机制

APScheduler 配置了文件清理（每小时）和数据库清理（每天凌晨 3 点），包含僵尸任务检测。

### ✅ 错误处理完善

全局异常处理器映射了所有自定义异常到合适的 HTTP 状态码，未捕获异常不会泄露 stack trace。

---

## 6. PRD 对齐检查

### P0 功能需求

| 需求 | 状态 | 说明 |
|------|------|------|
| F1-01 拖拽上传 | ✅ | DropZone 组件完整实现 |
| F1-02 点击上传 | ✅ | hidden file input + click handler |
| F1-03 文件校验 | ✅ | 前后端双重校验 |
| F2-01 PDF → DOCX | ⚠️ | 代码完整但 C-02 问题会导致实际失败 |
| F2-02 PDF → PPTX | ⚠️ | 同上 |
| F2-03~06 排版/图片/表格/字体 | ✅ | 依赖 pdf2docx 和 PyMuPDF 能力 |
| F5-01 单文件下载 | ✅ | download 端点实现 |
| F7-01 多文件上传 | ✅ | 支持批量 |
| F7-02 独立格式选择 | ✅ | 每个 FileItem 有独立 FormatSelector |
| F7-05 批量上限 10 | ✅ | maxBatchSize=10 |
| US-07 无需登录 | ✅ | 无认证系统 |
| AC-05 文件校验提示 | ✅ | 前端有明确的 toast 错误提示 |

### P1 功能需求

| 需求 | 状态 | 说明 |
|------|------|------|
| F1-04 上传进度 | ✅ | Axios onUploadProgress |
| F1-05 文件信息展示 | ✅ | 文件名、大小、页数 |
| F3-01 进度条 | ✅ | WebSocket 推送 + ProgressBar |
| F3-02 分阶段进度 | ✅ | parsing/converting/generating |
| F3-03 WebSocket 推送 | ✅ | 完整实现 |
| F4-01 PDF 预览 | ⚠️ | iframe 实现可用但非 PDF.js canvas |
| F4-02 DOCX 预览 | ❌ | 仅占位图，未实现 |
| F4-03 PPTX 预览 | ❌ | 仅占位图，未实现 |
| F5-02 打包下载 | ❌ | 端点未实现 (C-01) |
| F5-03 自动清理 | ✅ | APScheduler 24h 清理 |
| F6-01 历史列表 | ✅ | HistoryPage + localStorage + 后端 |
| F6-02 重新下载 | ✅ | HistoryItem 有下载按钮 |
| F7-03 批量进度 | ✅ | 每个 task 独立进度条 |
| F7-04 批量下载 | ❌ | 端点未实现 (C-01) |
| F8-01~08 API 模块 | ⚠️ | 缺 2 个端点，其余完整 |
| AC-07 实时进度 | ✅ | WebSocket + UI 进度条 |
| AC-10 API 可用 | ⚠️ | 缺 2 个端点 |
| AC-11 Swagger 文档 | ✅ | FastAPI 自动生成 |

---

## 7. 最终结论

### **CONDITIONAL_PASS** ✅⚠️

代码整体质量良好，架构设计执行度高，P0 核心需求基本可满足。但存在 4 个关键问题必须在合并前修复：

1. **C-02**: task_id 不一致导致转换失败（所有转换功能不可用）
2. **C-03**: ConversionError 双重定义导致错误处理失效
3. **C-01**: 缺少 2 个 API 端点（batch-download, thumbnail）
4. **C-04**: `__pending__` 并发竞态条件

**修复优先级**:
1. C-02 + C-04（合并修复，重写 convert.py 的上传流程）
2. C-03（删除重复类定义）
3. C-01（添加缺失端点）
4. M-03（engine 变量遮蔽 — 直接影响稳定性）

其余重要和次要问题建议在后续迭代中修复。

---

*评审完成。建议开发团队优先修复 Critical 问题后重新提交评审。*
