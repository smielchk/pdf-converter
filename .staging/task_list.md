# Task List — pdf-converter

> 项目: pdf-converter
> 生成时间: 2026-04-16
> 模式: Standard (新建项目)

## 任务分解

### Phase 1: 后端基础设施 (Backend Foundation)

| Task ID | 任务描述 | 依赖 | 状态 |
|---------|---------|------|------|
| T01 | 后端项目骨架搭建（FastAPI app、目录结构、config、requirements.txt、pyproject.toml） | 无 | ✅ |
| T02 | SQLAlchemy 模型 + Pydantic Schema（ConversionTask 模型、所有请求/响应 Schema） | T01 | ✅ |
| T03 | 文件管理服务（FileService — 保存上传、校验类型/大小、路径管理、清理过期文件） | T02 | ✅ |
| T04 | 自定义异常 + 全局异常处理中间件 + Rate Limiter 中间件 | T02 | ✅ |
| T05 | WebSocket Manager（连接管理、进度广播） | T01 | ✅ |

### Phase 2: 转换引擎 (Conversion Engines)

| Task ID | 任务描述 | 依赖 | 状态 |
|---------|---------|------|------|
| T06 | 转换引擎基类 + 引擎注册表（BaseConvertEngine、registry） | T01 | ✅ |
| T07 | PDF → DOCX 引擎（pdf2docx 集成、进度回调、异常处理） | T06, T03 | ✅ |
| T08 | PDF → PPTX 引擎（PyMuPDF + python-pptx、页面图片模式） | T06, T03 | ✅ |

### Phase 3: API 层 (API Endpoints)

| Task ID | 任务描述 | 依赖 | 状态 |
|---------|---------|------|------|
| T09 | API 端点实现（convert、tasks、download、health、batch） | T03, T04, T05, T07, T08 | ✅ |
| T10 | 定时文件清理任务（APScheduler 后台任务） | T03, T04 | ✅ |

### Phase 4: 前端 (Frontend)

| Task ID | 任务描述 | 依赖 | 状态 |
|---------|---------|------|------|
| T11 | 前端项目骨架（React + Vite + TypeScript + Tailwind CSS + 目录结构） | 无 | ⏳ |
| T12 | TypeScript 类型定义 + API 服务层（Axios 实例、convertService、taskService） | T11 | ⏳ |
| T13 | Zustand Store（useAppStore、useUploadStore、useConvertStore） | T11, T12 | ⏳ |
| T14 | 通用组件（Button、ProgressBar、Toast、Spinner、ErrorBoundary） | T11 | ⏳ |
| T15 | 布局组件（Header、Footer、Layout） | T14 | ⏳ |
| T16 | 上传组件（DropZone、FileList、FileItem、FormatSelector、UploadProgress） | T14, T13 | ⏳ |
| T17 | 转换组件（ConvertButton、ProgressPanel、TaskProgressItem、ResultPanel） | T14, T13, T12 | ⏳ |
| T18 | WebSocket Hook（useWebSocket — 连接管理、断线重连） | T12 | ⏳ |
| T19 | 预览组件（PreviewModal、PdfPreview with PDF.js） | T14, T12 | ⏳ |
| T20 | 页面组件（HomePage、HistoryPage + 路由配置） | T15, T16, T17, T19 | ⏳ |
| T21 | 历史页面组件（HistoryList、HistoryItem、HistoryFilters + useHistory hook） | T14, T13 | ⏳ |

### Phase 5: 部署与集成 (Deployment & Integration)

| Task ID | 任务描述 | 依赖 | 状态 |
|---------|---------|------|------|
| T22 | 后端 Dockerfile（多阶段构建） | T09, T10 | ⏳ |
| T23 | 前端 Dockerfile（多阶段构建） | T20, T21 | ⏳ |
| T24 | Nginx 配置 + Docker Compose 编排 | T22, T23 | ⏳ |
| T25 | README.md + .env.example + Makefile | T24 | ⏳ |

---

## 依赖关系图

```
Phase 1 (并行):           T01 ──┬── T02 ──┬── T03 ──┐
                                 │         │         ├── T07
                         T01 ────┤         └── T04 ──┤
                                 │                    └── T08
                         T01 ────└── T05 ──────────────┘
                         T01 ────└── T06 ──────────────┘

Phase 2:                 T07 + T08 ──┐
                         T03 + T04 + T05 + T07 + T08 ──┤
                                                      └── T09 ── T10

Phase 4 (并行):          T11 ──┬── T12 ── T13
                                 │
                         T11 ───┤── T14 ── T15
                                 │
                                 └── T14 ── T16 (need T13)
                                            T17 (need T13)
                                            T19 (need T12)

                         T14 + T13 ── T21
                         T15 + T16 + T17 + T19 ── T20

Phase 5:                 T09 + T10 ── T22
                         T20 + T21 ── T23
                         T22 + T23 ── T24 ── T25
```

## 执行策略

### Wave 1 (并行 3 个子代理):
- **Dev-Backend**: T01 → T02 → T03 → T04 → T06 → T07 → T08 → T09 → T10
- **Dev-Frontend**: T11 → T12 → T13 → T14 → T15 → T16 → T17 → T18 → T19 → T20 → T21
- 两者可以并行推进（前端可先 mock API 开发）

### Wave 2:
- **Dev-Deploy**: T22 → T23 → T24 → T25
