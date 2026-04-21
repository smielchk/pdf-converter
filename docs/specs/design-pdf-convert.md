# 架构设计文档 — PDF to Word/PPT 在线转换平台 (pdf-converter)

> 版本: 1.0.0  
> 日期: 2026-04-16  
> 作者: Architect Agent  
> 基于: PRD v1.0.0-draft

---

## 目录

1. [系统架构总览](#1-系统架构总览)
2. [前端架构设计](#2-前端架构设计)
3. [后端架构设计](#3-后端架构设计)
4. [转换引擎详细设计](#4-转换引擎详细设计)
5. [API 详细设计](#5-api-详细设计)
6. [数据库设计](#6-数据库设计)
7. [文件存储设计](#7-文件存储设计)
8. [部署架构设计](#8-部署架构设计)
9. [安全设计](#9-安全设计)
10. [内部实现流程图](#10-内部实现流程图)

---

## 1. 系统架构总览

### 1.1 整体架构图

```mermaid
graph TB
    subgraph Client["浏览器客户端"]
        Browser["React SPA<br/>(TypeScript + Vite)"]
        PDFViewer["PDF.js 预览"]
    end

    subgraph Nginx["Nginx 反向代理"]
        Static["静态文件服务<br/>/ → React build"]
        Proxy["API 反向代理<br/>/api/*, /ws/* → Backend"]
    end

    subgraph Backend["FastAPI 后端服务"]
        APIRouter["API Router"]
        WSManager["WebSocket Manager"]
        UploadHandler["上传处理器"]
        ConvertEngine["转换引擎"]
        FileService["文件管理服务"]
        TaskScheduler["任务调度器"]
    end

    subgraph Storage["存储层"]
        SQLite["SQLite 数据库<br/>converter.db"]
        FS["本地文件系统<br/>data/"]
    end

    subgraph Conversion["转换 Worker (同步线程池)"]
        PDF2DOCX["pdf2docx<br/>PDF → DOCX"]
        PDF2PPTX["PyMuPDF + python-pptx<br/>PDF → PPTX"]
    end

    Browser -->|"HTTP / WS"| Nginx
    Nginx --> Static
    Nginx --> Proxy
    Proxy -->|"HTTP"| APIRouter
    Proxy -->|"WebSocket"| WSManager
    APIRouter --> UploadHandler
    APIRouter --> FileService
    UploadHandler --> FileService
    UploadHandler --> TaskScheduler
    TaskScheduler --> ConvertEngine
    ConvertEngine --> PDF2DOCX
    ConvertEngine --> PDF2PPTX
    TaskScheduler --> WSManager
    FileService --> FS
    TaskScheduler --> SQLite
    APIRouter --> SQLite
```

### 1.2 前后端分离架构说明

**架构风格**: 前后端完全分离的单体架构。

| 层次 | 技术 | 职责 |
|------|------|------|
| **前端** | React 18 + TypeScript + Vite | UI 渲染、文件上传、状态管理、WebSocket 客户端 |
| **Nginx** | 反向代理 + 静态服务 | 前端静态资源托管、API 反向代理、SSL 终止、Gzip |
| **后端** | FastAPI + Uvicorn (ASGI) | REST API、WebSocket 服务、文件处理、转换调度 |
| **转换层** | pdf2docx / PyMuPDF + python-pptx | PDF 格式转换（同步执行，通过线程池隔离） |
| **存储** | SQLite + 本地文件系统 | 任务元数据、上传/输出文件 |

**通信方式**:
- 前端 ↔ 后端: REST API (HTTP/JSON) + WebSocket (进度推送)
- 后端 ↔ 转换引擎: 同步调用，在 `run_in_executor` 线程池中执行，避免阻塞事件循环
- 后端 ↔ SQLite: SQLAlchemy 同步引擎（SQLite 不支持 async，通过线程池访问）
- 后端 ↔ 文件系统: 直接 I/O，在任务上下文中执行

**关键设计决策**:
1. **单体而非微服务**: MVP 阶段单机部署，转换任务量可控，无需分布式调度。
2. **线程池隔离转换**: 转换是 CPU 密集型操作，使用 `asyncio.to_thread()` 在线程池中执行，不阻塞 FastAPI 事件循环。
3. **SQLite 而非 PostgreSQL**: 单机场景足够，零运维成本，符合"轻量工具"定位。
4. **Nginx 作为统一入口**: 前端静态文件和后端 API 共用同一域名和端口，简化部署和 CORS 配置。

### 1.3 目录结构设计

```
pdf-converter/
├── .github/
│   └── workflows/
│       └── ci.yml
├── frontend/                          # 前端项目
│   ├── public/
│   │   └── favicon.svg
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── stores/
│   │   ├── types/
│   │   ├── utils/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── Dockerfile
├── backend/                           # 后端项目
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── engines/
│   │   ├── ws/
│   │   ├── middleware/
│   │   └── main.py
│   ├── alembic/
│   │   └── versions/
│   ├── tests/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── pyproject.toml
├── docker-compose.yml
├── nginx/
│   └── default.conf
├── .env.example
├── README.md
├── .staging/
│   ├── prd.md
│   └── architecture_design.md
└── Makefile
```

---

## 2. 前端架构设计

### 2.1 React 项目目录结构（到文件级别）

```
frontend/
├── public/
│   ├── favicon.svg
│   └── robots.txt
├── src/
│   ├── components/                    # UI 组件
│   │   ├── layout/
│   │   │   ├── Header.tsx             # 顶部导航栏
│   │   │   ├── Footer.tsx             # 底部栏
│   │   │   └── Layout.tsx             # 页面布局容器
│   │   ├── upload/
│   │   │   ├── DropZone.tsx           # 拖拽上传区域
│   │   │   ├── FileList.tsx           # 已选文件列表
│   │   │   ├── FileItem.tsx           # 单个文件条目（含格式选择、预览、删除）
│   │   │   ├── FormatSelector.tsx     # 目标格式选择器 (Word / PPT)
│   │   │   └── UploadProgress.tsx     # 上传进度条
│   │   ├── convert/
│   │   │   ├── ConvertButton.tsx      # 开始转换按钮
│   │   │   ├── ProgressPanel.tsx      # 转换进度面板
│   │   │   ├── TaskProgressItem.tsx   # 单个任务进度条
│   │   │   └── ResultPanel.tsx        # 转换结果面板（下载/预览）
│   │   ├── preview/
│   │   │   ├── PreviewModal.tsx       # 预览弹窗容器
│   │   │   ├── PdfPreview.tsx         # PDF.js 预览组件
│   │   │   └── DocPreview.tsx         # DOCX/PPTX 缩略图预览
│   │   ├── history/
│   │   │   ├── HistoryList.tsx        # 历史记录列表
│   │   │   ├── HistoryItem.tsx        # 单条历史记录
│   │   │   └── HistoryFilters.tsx     # 筛选/搜索栏
│   │   └── common/
│   │       ├── ProgressBar.tsx        # 通用进度条
│   │       ├── Toast.tsx              # 轻量通知
│   │       ├── Button.tsx             # 通用按钮
│   │       ├── Spinner.tsx            # 加载动画
│   │       └── ErrorBoundary.tsx      # 错误边界
│   ├── hooks/                         # 自定义 Hooks
│   │   ├── useWebSocket.ts            # WebSocket 连接管理
│   │   ├── useFileUpload.ts           # 文件上传逻辑
│   │   ├── useConvert.ts              # 转换流程控制
│   │   ├── useDownload.ts             # 文件下载
│   │   └── useHistory.ts             # 历史记录 (localStorage)
│   ├── pages/                         # 页面组件
│   │   ├── HomePage.tsx               # 首页（上传 + 转换）
│   │   └── HistoryPage.tsx            # 转换历史页
│   ├── services/                      # API 调用层
│   │   ├── api.ts                     # Axios 实例配置
│   │   ├── convertService.ts          # 转换相关 API
│   │   ├── taskService.ts             # 任务查询 API
│   │   └── wsService.ts               # WebSocket 客户端
│   ├── stores/                        # Zustand 状态管理
│   │   ├── useUploadStore.ts          # 上传状态
│   │   ├── useConvertStore.ts         # 转换状态
│   │   └── useAppStore.ts             # 全局应用状态
│   ├── types/                         # TypeScript 类型定义
│   │   ├── task.ts                    # 任务相关类型
│   │   ├── api.ts                     # API 请求/响应类型
│   │   └── ws.ts                      # WebSocket 消息类型
│   ├── utils/                         # 工具函数
│   │   ├── fileUtils.ts               # 文件大小格式化、类型校验
│   │   ├── downloadUtils.ts           # 单文件/ZIP 下载工具
│   │   └── constants.ts               # 常量定义
│   ├── App.tsx                        # 应用根组件 + 路由
│   ├── main.tsx                       # 入口文件
│   └── index.css                      # 全局样式 (Tailwind)
├── index.html
├── package.json
├── tsconfig.json
├── tsconfig.node.json
├── vite.config.ts
├── tailwind.config.ts
├── postcss.config.js
└── Dockerfile
```

### 2.2 组件树设计

```mermaid
graph TD
    App["App<br/>(Router)"]
    App --> HomePage["HomePage"]
    App --> HistoryPage["HistoryPage"]

    HomePage --> Layout["Layout"]
    Layout --> Header["Header"]
    Layout --> Footer["Footer"]

    HomePage --> DropZone["DropZone"]
    HomePage --> FileList["FileList"]
    HomePage --> ConvertButton["ConvertButton"]
    HomePage --> ProgressPanel["ProgressPanel"]
    HomePage --> ResultPanel["ResultPanel"]

    FileList --> FileItem1["FileItem × N"]
    FileItem1 --> FormatSelector["FormatSelector"]
    FileItem1 --> UploadProgress["UploadProgress"]

    ProgressPanel --> TaskProgressItem1["TaskProgressItem × N"]

    ResultPanel --> DownloadItem["下载项 × N"]

    HomePage --> PreviewModal["PreviewModal (条件渲染)"]
    PreviewModal --> PdfPreview["PdfPreview"]
    PreviewModal --> DocPreview["DocPreview"]

    HistoryPage --> HistoryFilters["HistoryFilters"]
    HistoryPage --> HistoryList["HistoryList"]
    HistoryList --> HistoryItem1["HistoryItem × N"]

    App --> ErrorBoundary["ErrorBoundary"]
    App --> Toast["Toast"]
```

### 2.3 状态管理方案（Zustand Store 设计）

采用 Zustand 进行轻量级状态管理，分为三个 store：

#### useAppStore — 全局应用状态

```typescript
interface AppState {
  // 应用配置
  maxFileSize: number;           // 50 * 1024 * 1024 (50MB)
  maxBatchSize: number;          // 10
  supportedFormats: string[];    // ['docx', 'pptx']

  // UI 状态
  toasts: Toast[];
  isPreviewOpen: boolean;
  previewFile: FileInfo | null;

  // Actions
  addToast: (toast: Omit<Toast, 'id'>) => void;
  removeToast: (id: string) => void;
  openPreview: (file: FileInfo) => void;
  closePreview: () => void;
}
```

#### useUploadStore — 上传状态

```typescript
interface UploadState {
  // 选中的文件列表
  files: FileItem[];
  // 是否正在上传
  isUploading: boolean;
  // 全局上传进度 (0-100)
  uploadProgress: number;

  // Actions
  addFiles: (files: File[]) => void;         // 校验 + 添加
  removeFile: (id: string) => void;
  setTargetFormat: (id: string, format: 'docx' | 'pptx') => void;
  setAllFormats: (format: 'docx' | 'pptx') => void;
  clearFiles: () => void;
  setUploading: (uploading: boolean) => void;
  setUploadProgress: (progress: number) => void;
}

// FileItem 结构
interface FileItem {
  id: string;                      // 客户端生成的唯一 ID (crypto.randomUUID)
  file: File;                      // 原生 File 对象
  name: string;
  size: number;
  pageCount: number | null;        // 上传后由后端返回
  targetFormat: 'docx' | 'pptx';
  status: 'pending' | 'uploading' | 'uploaded' | 'converting' | 'completed' | 'failed';
  progress: number;                // 0-100
  stage: string;                   // 'parsing' | 'converting' | 'generating'
  message: string;                 // 状态描述信息
  error: string | null;            // 错误信息
  taskId: string | null;           // 后端返回的任务 ID
  outputFilename: string | null;   // 转换结果文件名
  thumbnailUrl: string | null;     // 缩略图 URL
}
```

#### useConvertStore — 转换状态

```typescript
interface ConvertState {
  // 转换中的任务 (WebSocket 订阅)
  activeTasks: Map<string, TaskProgress>;

  // Actions
  startConversion: () => Promise<void>;       // 触发批量转换
  updateTaskProgress: (taskId: string, progress: TaskProgress) => void;
  completeTask: (taskId: string, outputFilename: string) => void;
  failTask: (taskId: string, error: string) => void;
  removeTask: (taskId: string) => void;
  clearCompleted: () => void;
}

interface TaskProgress {
  taskId: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  stage: 'parsing' | 'converting' | 'generating';
  message: string;
}
```

### 2.4 路由设计

```typescript
// App.tsx — React Router v6 配置
const routes = [
  {
    path: '/',
    element: <Layout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'history', element: <HistoryPage /> },
    ],
  },
  // SPA fallback — 所有未匹配路由重定向到首页
  { path: '*', element: <Navigate to="/" replace /> },
];
```

| 路由 | 页面组件 | 描述 |
|------|---------|------|
| `/` | `HomePage` | 核心转换界面（上传 + 转换 + 结果） |
| `/history` | `HistoryPage` | 转换历史列表 |

### 2.5 WebSocket 客户端集成方案

```typescript
// hooks/useWebSocket.ts
interface UseWebSocketOptions {
  taskId: string;
  onProgress: (data: WSProgressMessage) => void;
  onComplete: (data: WSCompleteMessage) => void;
  onError: (data: WSErrorMessage) => void;
  reconnect?: boolean;        // 默认 true
  maxRetries?: number;        // 默认 3
  reconnectInterval?: number; // 默认 2000ms
}

function useWebSocket(options: UseWebSocketOptions) {
  // 1. 根据 window.location 构造 WebSocket URL
  // 2. 连接 ws://host/ws/progress/{taskId}
  // 3. 监听 message 事件，解析 JSON，根据 type 分发
  // 4. 断线自动重连 (指数退避: 2s, 4s, 8s)
  // 5. 组件卸载时关闭连接
  // 6. 返回 { isConnected, reconnectCount, close }
}
```

**WebSocket 消息类型**:

```typescript
// types/ws.ts
type WSMessage =
  | WSProgressMessage
  | WSCompleteMessage
  | WSErrorMessage;

interface WSProgressMessage {
  type: 'progress';
  task_id: string;
  status: 'processing';
  progress: number;         // 0-100
  stage: 'parsing' | 'converting' | 'generating';
  message: string;
}

interface WSCompleteMessage {
  type: 'complete';
  task_id: string;
  status: 'completed';
  progress: 100;
  output_filename: string;
  download_url: string;
}

interface WSErrorMessage {
  type: 'error';
  task_id: string;
  status: 'failed';
  error: string;
}
```

### 2.6 关键组件 Props/State 设计

#### DropZone 组件

```typescript
interface DropZoneProps {
  onFilesAdded: (files: File[]) => void;
  disabled?: boolean;            // 正在上传/转换时禁用
  maxSize: number;               // 最大文件大小 (bytes)
  maxFiles: number;              // 最大文件数量
  currentFileCount: number;      // 当前已选文件数
}

// 内部状态: isDragOver (boolean)
// 行为: dragover/drop 事件监听, 点击触发 hidden file input
// 校验: 文件类型 (PDF magic bytes + 扩展名), 大小, 数量
```

#### FileItem 组件

```typescript
interface FileItemProps {
  item: FileItem;
  onRemove: (id: string) => void;
  onFormatChange: (id: string, format: 'docx' | 'pptx') => void;
  onPreview: (item: FileItem) => void;
  onDownload?: () => void;       // 转换完成后可用
}

// 展示: 文件名、大小、页数、目标格式选择器
// 状态相关: 上传进度条、转换进度条、错误提示
// 操作: 预览、删除、下载 (条件渲染)
```

#### ProgressPanel 组件

```typescript
interface ProgressPanelProps {
  tasks: FileItem[];             // status 为 converting/completed/failed 的任务
}

// 渲染: 遍历 tasks，每个渲染一个 TaskProgressItem
// 每个 TaskProgressItem:
//   - 文件名 + 目标格式
//   - 进度条 (百分比 + 阶段文字)
//   - 完成: 显示下载按钮
//   - 失败: 显示错误信息 + 重试按钮
```

#### PreviewModal 组件

```typescript
interface PreviewModalProps {
  isOpen: boolean;
  onClose: () => void;
  file: {
    name: string;
    type: 'pdf' | 'docx' | 'pptx';
    url?: string;                // 文件 URL (用于 PDF.js 或 DOCX 预览)
    taskId?: string;             // 用于获取预览 URL
  };
}

// PDF 预览: 使用 PDF.js canvas 渲染，支持翻页和缩放
// DOCX 预览: 使用 mammoth.js 转 HTML 渲染，或仅显示缩略图
// PPTX 预览: 仅显示缩略图（后端生成首页图片）
```

---

## 3. 后端架构设计

### 3.1 FastAPI 项目目录结构（到文件级别）

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI 应用实例 + 生命周期
│   ├── api/
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── router.py           # v1 API 总路由 (/api/v1)
│   │   │   ├── convert.py          # 转换接口 (POST /convert)
│   │   │   ├── tasks.py            # 任务查询 (GET /tasks, GET /tasks/{id})
│   │   │   ├── download.py         # 文件下载 (GET /tasks/{id}/download)
│   │   │   └── health.py           # 健康检查 (GET /health)
│   │   └── deps.py                 # 依赖注入 (get_db, get_settings)
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py               # Pydantic Settings 配置
│   │   ├── exceptions.py           # 自定义异常类
│   │   └── responses.py            # 统一响应模型
│   ├── models/
│   │   ├── __init__.py
│   │   └── task.py                 # SQLAlchemy 模型 (ConversionTask)
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── task.py                 # Task 请求/响应 Schema
│   │   └── common.py              # 通用 Schema (Error, PaginatedResponse)
│   ├── services/
│   │   ├── __init__.py
│   │   ├── task_service.py         # 任务 CRUD + 业务逻辑
│   │   └── file_service.py         # 文件管理 (保存、清理、路径)
│   ├── engines/
│   │   ├── __init__.py
│   │   ├── base.py                 # 转换引擎抽象基类
│   │   ├── pdf_to_docx.py          # PDF → DOCX 引擎
│   │   ├── pdf_to_pptx.py          # PDF → PPTX 引擎
│   │   └── registry.py             # 引擎注册表
│   ├── ws/
│   │   ├── __init__.py
│   │   ├── manager.py              # WebSocket 连接管理器
│   │   └── progress.py             # 进度推送逻辑
│   └── middleware/
│       ├── __init__.py
│       ├── cors.py                 # CORS 配置
│       ├── error_handler.py        # 全局异常处理
│       └── rate_limit.py           # 速率限制
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 001_initial.py          # 初始迁移
├── tests/
│   ├── __init__.py
│   ├── conftest.py                 # pytest fixtures
│   ├── test_convert.py
│   ├── test_tasks.py
│   ├── test_engines/
│   │   ├── test_pdf_to_docx.py
│   │   └── test_pdf_to_pptx.py
│   └── test_ws.py
├── requirements.txt
├── pyproject.toml
├── Dockerfile
└── alembic.ini
```

### 3.2 模块划分与职责

| 模块 | 路径 | 职责 |
|------|------|------|
| **API 层** | `app/api/v1/` | HTTP 端点定义、请求解析、响应序列化、依赖注入 |
| **核心配置** | `app/core/` | 全局配置 (Settings)、自定义异常、统一响应格式 |
| **数据模型** | `app/models/` | SQLAlchemy ORM 模型定义 |
| **Schema** | `app/schemas/` | Pydantic 请求/响应模型，数据校验 |
| **服务层** | `app/services/` | 业务逻辑 (任务管理、文件管理)，连接 API 层和数据层 |
| **转换引擎** | `app/engines/` | PDF 格式转换实现，可插拔设计 |
| **WebSocket** | `app/ws/` | WebSocket 连接管理、进度推送 |
| **中间件** | `app/middleware/` | CORS、全局错误处理、速率限制 |

### 3.3 核心类/函数设计

#### 转换引擎抽象基类 (`engines/base.py`)

```python
from abc import ABC, abstractmethod
from typing import Callable, Optional
from pathlib import Path

class BaseConvertEngine(ABC):
    """转换引擎抽象基类"""

    def __init__(self, input_path: Path, output_path: Path):
        self.input_path = input_path
        self.output_path = output_path

    @abstractmethod
    async def convert(
        self,
        progress_callback: Optional[Callable[[int, str, str], None]] = None,
        # progress_callback(current_page: int, stage: str, message: str)
    ) -> dict:
        """
        执行转换。

        Args:
            progress_callback: 进度回调函数 (current_page, stage, message)

        Returns:
            dict with keys:
                - output_path: Path
                - page_count: int
                - output_size: int (bytes)
                - warnings: list[str]
        """
        ...

    @abstractmethod
    def validate_input(self) -> bool:
        """校验输入文件是否可转换"""
        ...

    @property
    @abstractmethod
    def target_format(self) -> str:
        """目标格式标识 ('docx' / 'pptx')"""
        ...


class ConversionError(Exception):
    """转换引擎异常"""
    def __init__(self, message: str, code: str = "CONVERSION_FAILED"):
        self.code = code
        self.message = message
        super().__init__(message)
```

#### 文件管理服务 (`services/file_service.py`)

```python
from pathlib import Path
from fastapi import UploadFile
import shutil
import uuid

class FileService:
    def __init__(self, base_dir: Path, settings):
        self.uploads_dir = base_dir / "uploads"
        self.outputs_dir = base_dir / "outputs"
        self.max_file_size = settings.MAX_FILE_SIZE  # 50MB
        self.allowed_mime_types = ["application/pdf"]
        self.pdf_magic_bytes = b"%PDF-"

    async def save_upload(
        self,
        file: UploadFile,
        task_id: str,
    ) -> dict:
        """
        保存上传文件并校验。

        Returns:
            dict: {path, filename, size, page_count}
        Raises:
            InvalidFileError: 文件类型或大小不合法
        """
        # 1. 读取前 5 bytes 校验 magic bytes
        # 2. 校验文件大小
        # 3. 创建 task_id 子目录
        # 4. 保存文件到 uploads/{task_id}/{filename}
        # 5. 使用 PyMuPDF 获取页数
        ...

    def get_output_path(self, task_id: str, filename: str) -> Path:
        """获取输出文件路径"""
        return self.outputs_dir / task_id / filename

    def cleanup_task_files(self, task_id: str) -> None:
        """清理任务关联的所有文件 (uploads + outputs)"""
        ...

    def cleanup_expired_files(self, max_age_hours: int = 24) -> int:
        """
        清理过期文件。
        遍历 uploads/ 和 outputs/，删除创建时间超过 max_age_hours 的目录。
        Returns: 清理的文件数量
        """
        ...
```

#### WebSocket 管理器 (`ws/manager.py`)

```python
from fastapi import WebSocket
from typing import Dict, Set
import json
import asyncio

class WebSocketManager:
    """WebSocket 连接管理器 — 按 task_id 管理连接"""

    def __init__(self):
        # task_id -> set of WebSocket connections
        self._connections: Dict[str, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, task_id: str) -> None:
        """注册新连接"""
        await websocket.accept()
        async with self._lock:
            if task_id not in self._connections:
                self._connections[task_id] = set()
            self._connections[task_id].add(websocket)

    async def disconnect(self, websocket: WebSocket, task_id: str) -> None:
        """移除连接"""
        async with self._lock:
            if task_id in self._connections:
                self._connections[task_id].discard(websocket)
                if not self._connections[task_id]:
                    del self._connections[task_id]

    async def broadcast_to_task(
        self, task_id: str, message: dict
    ) -> None:
        """向订阅指定 task_id 的所有连接广播消息"""
        async with self._lock:
            connections = self._connections.get(task_id, set()).copy()
        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception:
                await self.disconnect(ws, task_id)

    async def send_progress(
        self, task_id: str, progress: int, stage: str, message: str
    ) -> None:
        """发送进度更新"""
        await self.broadcast_to_task(task_id, {
            "type": "progress",
            "task_id": task_id,
            "status": "processing",
            "progress": progress,
            "stage": stage,
            "message": message,
        })

    async def send_complete(
        self, task_id: str, output_filename: str, download_url: str
    ) -> None:
        """发送完成通知"""
        await self.broadcast_to_task(task_id, {
            "type": "complete",
            "task_id": task_id,
            "status": "completed",
            "progress": 100,
            "output_filename": output_filename,
            "download_url": download_url,
        })

    async def send_error(self, task_id: str, error: str) -> None:
        """发送错误通知"""
        await self.broadcast_to_task(task_id, {
            "type": "error",
            "task_id": task_id,
            "status": "failed",
            "error": error,
        })

    @property
    def active_connections(self) -> int:
        """当前活跃连接总数"""
        return sum(len(conns) for conns in self._connections.values())
```

### 3.4 SQLAlchemy 模型设计（完整字段定义）

```python
# models/task.py
from sqlalchemy import (
    Column, String, Integer, DateTime, Text, CheckConstraint, Index
)
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime, timedelta, timezone
import uuid


class Base(DeclarativeBase):
    pass


class ConversionTask(Base):
    __tablename__ = "conversion_tasks"

    id = Column(
        String(32),
        primary_key=True,
        default=lambda: uuid.uuid4().hex,
    )
    original_filename = Column(String(512), nullable=False, comment="原始文件名")
    original_file_path = Column(String(1024), nullable=False, comment="上传文件存储路径")
    output_filename = Column(String(512), nullable=True, comment="输出文件名")
    output_file_path = Column(String(1024), nullable=True, comment="输出文件存储路径")
    target_format = Column(
        String(10),
        nullable=False,
        comment="目标格式: docx / pptx",
    )
    status = Column(
        String(20),
        nullable=False,
        default="pending",
        comment="任务状态: pending/processing/completed/failed",
    )
    progress = Column(
        Integer,
        nullable=False,
        default=0,
        comment="进度百分比 0-100",
    )
    page_count = Column(Integer, nullable=True, comment="PDF 页数")
    file_size = Column(Integer, nullable=False, comment="原始文件大小 (bytes)")
    error_message = Column(Text, nullable=True, comment="错误信息")
    created_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    completed_at = Column(DateTime, nullable=True, comment="完成时间")
    expires_at = Column(
        DateTime,
        nullable=False,
        comment="文件过期时间",
        default=lambda: datetime.now(timezone.utc) + timedelta(hours=24),
    )

    __table_args__ = (
        CheckConstraint(
            "target_format IN ('docx', 'pptx')",
            name="ck_target_format",
        ),
        CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_status",
        ),
        CheckConstraint(
            "progress >= 0 AND progress <= 100",
            name="ck_progress_range",
        ),
        Index("idx_tasks_status", "status"),
        Index("idx_tasks_created_at", "created_at"),
        Index("idx_tasks_expires_at", "expires_at"),
    )

    def to_dict(self) -> dict:
        """序列化为字典"""
        return {
            "id": self.id,
            "original_filename": self.original_filename,
            "output_filename": self.output_filename,
            "target_format": self.target_format,
            "status": self.status,
            "progress": self.progress,
            "page_count": self.page_count,
            "file_size": self.file_size,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "download_url": (
                f"/api/v1/tasks/{self.id}/download"
                if self.status == "completed" and self.output_file_path
                else None
            ),
        }
```

### 3.5 Pydantic Schema 设计（请求/响应模型）

```python
# schemas/task.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ========== 请求 ==========

class ConvertRequest:
    """转换请求 — 通过 multipart/form-data 提交，不单独定义 Pydantic model"""
    # file: UploadFile (PDF 文件, required)
    # target_format: str = Form("docx" | "pptx")
    pass


class TaskListQuery(BaseModel):
    """任务列表查询参数"""
    status: Optional[str] = Field(None, description="按状态过滤: pending/processing/completed/failed")
    limit: int = Field(20, ge=1, le=100, description="返回数量")
    offset: int = Field(0, ge=0, description="偏移量")


# ========== 响应 ==========

class TaskResponse(BaseModel):
    """任务响应"""
    id: str
    original_filename: str
    output_filename: Optional[str] = None
    target_format: str
    status: str
    progress: int
    page_count: Optional[int] = None
    file_size: int
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None
    expires_at: datetime
    download_url: Optional[str] = None

    model_config = {"from_attributes": True}


class TaskCreateResponse(BaseModel):
    """创建任务响应"""
    task: TaskResponse


class TaskDetailResponse(BaseModel):
    """任务详情响应"""
    task: TaskResponse


class TaskListResponse(BaseModel):
    """任务列表响应"""
    tasks: list[TaskResponse]
    total: int
    limit: int
    offset: int


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = "ok"
    version: str = "1.0.0"


# ========== 通用 ==========

class ErrorResponse(BaseModel):
    """统一错误响应"""
    error: ErrorDetail

class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Optional[str] = None


class UploadMetaResponse(BaseModel):
    """上传后返回的文件元数据"""
    task_id: str
    original_filename: str
    file_size: int
    page_count: int
    target_format: str
```

### 3.6 中间件设计

#### CORS 中间件 (`middleware/cors.py`)

```python
from fastapi.middleware.cors import CORSMiddleware

def setup_cors(app, settings):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,   # ["*"] 或具体域名列表
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["*"],
    )
```

#### 全局异常处理 (`middleware/error_handler.py`)

```python
from fastapi import Request
from fastapi.responses import JSONResponse
from app.core.exceptions import (
    InvalidFileError,
    FileTooLargeError,
    TaskNotFoundError,
    FileExpiredError,
    ConversionError,
    RateLimitError,
)

# 异常 → HTTP 状态码 + 错误码 映射
EXCEPTION_MAPPING = {
    InvalidFileError:  (400, "INVALID_FILE_TYPE"),
    FileTooLargeError: (400, "FILE_TOO_LARGE"),
    TaskNotFoundError: (404, "TASK_NOT_FOUND"),
    FileExpiredError:  (410, "FILE_EXPIRED"),
    ConversionError:   (500, "CONVERSION_FAILED"),
    RateLimitError:    (429, "RATE_LIMITED"),
}

async def global_exception_handler(request: Request, exc: Exception):
    status_code, error_code = EXCEPTION_MAPPING.get(
        type(exc), (500, "INTERNAL_ERROR")
    )
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": error_code,
                "message": str(exc),
                "details": None,
            }
        },
    )
```

#### 速率限制中间件 (`middleware/rate_limit.py`)

```python
from collections import defaultdict
import time

class RateLimiter:
    """基于内存的滑动窗口速率限制器"""

    def __init__(self, max_requests: int = 30, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, client_ip: str) -> bool:
        now = time.time()
        # 清理过期记录
        self._requests[client_ip] = [
            t for t in self._requests[client_ip]
            if now - t < self.window
        ]
        if len(self._requests[client_ip]) >= self.max_requests:
            return False
        self._requests[client_ip].append(now)
        return True

# 作为 FastAPI 依赖注入使用
async def rate_limit_dependency(request: Request, limiter: RateLimiter):
    client_ip = request.client.host
    if not limiter.is_allowed(client_ip):
        raise RateLimitError("Too many requests, please try again later")
```

#### 文件清理中间件（后台定时任务）

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler

def setup_file_cleanup(app, file_service: FileService):
    """在应用启动时注册定时文件清理任务"""
    scheduler = AsyncIOScheduler()

    async def cleanup_job():
        cleaned = await asyncio.to_thread(
            file_service.cleanup_expired_files, max_age_hours=24
        )
        logger.info(f"Cleaned up {cleaned} expired files")

    scheduler.add_job(cleanup_job, "interval", hours=1)
    scheduler.start()

    @app.on_event("shutdown")
    async def shutdown_scheduler():
        scheduler.shutdown()
```

### 3.7 WebSocket 连接管理器设计

详见 [3.3 核心类/函数设计](#33-核心类函数设计) 中的 `WebSocketManager` 实现。

**WebSocket 端点注册**:

```python
# ws/progress.py
from fastapi import WebSocket, WebSocketDisconnect
from app.ws.manager import ws_manager

@router.websocket("/ws/progress/{task_id}")
async def ws_progress(websocket: WebSocket, task_id: str):
    await ws_manager.connect(websocket, task_id)
    try:
        while True:
            # 保持连接，接收客户端心跳
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, task_id)
```

**关键设计点**:
- 按 `task_id` 分组管理连接，同一任务的多个浏览器标签共享进度推送
- 使用 `asyncio.Lock` 保证连接注册/注销的线程安全
- `broadcast_to_task` 对异常连接自动清理
- 客户端可发送 `"ping"` 保持连接活跃，服务端回复 `"pong"`

---

## 4. 转换引擎详细设计

### 4.1 PDF → DOCX 转换流程 (`engines/pdf_to_docx.py`)

```python
from pdf2docx import Converter as Pdf2DocxConverter
from pathlib import Path
from app.engines.base import BaseConvertEngine, ConversionError
import fitz  # PyMuPDF
import logging

logger = logging.getLogger(__name__)


class PdfToDocxEngine(BaseConvertEngine):
    @property
    def target_format(self) -> str:
        return "docx"

    def validate_input(self) -> bool:
        """校验 PDF 文件可读"""
        try:
            doc = fitz.open(str(self.input_path))
            if doc.is_encrypted:
                raise ConversionError(
                    "PDF is encrypted and cannot be converted",
                    code="ENCRYPTED_PDF",
                )
            doc.close()
            return True
        except ConversionError:
            raise
        except Exception as e:
            raise ConversionError(f"Failed to read PDF: {e}")

    async def convert(
        self,
        progress_callback=None,
    ) -> dict:
        """
        使用 pdf2docx 进行 PDF → DOCX 转换。

        流程:
        1. 打开 PDF，获取总页数
        2. 创建 pdf2docx Converter 实例
        3. 设置进度回调，映射到统一进度接口
        4. 执行转换
        5. 验证输出文件
        6. 返回结果元数据
        """
        def _do_convert():
            try:
                # Step 1: 解析 PDF
                doc = fitz.open(str(self.input_path))
                page_count = len(doc)
                doc.close()

                if page_count == 0:
                    raise ConversionError("PDF has no pages")

                if progress_callback:
                    progress_callback(0, "parsing", f"正在解析 {page_count} 页 PDF...")

                # Step 2: 创建转换器
                cv = Pdf2DocxConverter(str(self.input_path))

                # Step 3: 设置 pdf2docx 内部进度回调
                def _pdf2docx_progress(percent: float):
                    if progress_callback:
                        # 映射 pdf2docx 的百分比到我们的阶段
                        if percent < 20:
                            stage = "parsing"
                            message = f"正在解析 PDF ({percent:.0f}%)..."
                        else:
                            stage = "converting"
                            message = f"正在转换第 {int(page_count * percent / 100)}/{page_count} 页..."
                        progress_callback(int(percent), stage, message)

                # Step 4: 执行转换
                if progress_callback:
                    progress_callback(5, "converting", "开始转换...")
                cv.convert(str(self.output_path), progress_callback=_pdf2docx_progress)
                cv.close()

                # Step 5: 验证输出
                output_path = Path(str(self.output_path))
                if not output_path.exists():
                    raise ConversionError("Output file was not created")

                output_size = output_path.stat().st_size
                if output_size == 0:
                    raise ConversionError("Output file is empty")

                if progress_callback:
                    progress_callback(100, "generating", "转换完成！")

                return {
                    "output_path": str(output_path),
                    "page_count": page_count,
                    "output_size": output_size,
                    "warnings": [],
                }

            except ConversionError:
                raise
            except Exception as e:
                logger.exception("PDF to DOCX conversion failed")
                raise ConversionError(f"Conversion failed: {e}")

        # 在线程池中执行同步转换
        import asyncio
        return await asyncio.to_thread(_do_convert)
```

### 4.2 PDF → PPTX 转换流程 (`engines/pdf_to_pptx.py`)

```python
from pptx import Presentation
from pptx.util import Inches
from app.engines.base import BaseConvertEngine, ConversionError
import fitz  # PyMuPDF
from PIL import Image
from pathlib import Path
import io
import logging

logger = logging.getLogger(__name__)


class PdfToPptxEngine(BaseConvertEngine):
    def __init__(self, input_path: Path, output_path: Path, mode: str = "image"):
        """
        Args:
            mode: "image" (图片幻灯片模式，高保真) | "editable" (可编辑文本模式)
        """
        super().__init__(input_path, output_path)
        self.mode = mode
        self.dpi = 200  # 页面图片 DPI

    @property
    def target_format(self) -> str:
        return "pptx"

    def validate_input(self) -> bool:
        try:
            doc = fitz.open(str(self.input_path))
            if doc.is_encrypted:
                raise ConversionError(
                    "PDF is encrypted and cannot be converted",
                    code="ENCRYPTED_PDF",
                )
            doc.close()
            return True
        except ConversionError:
            raise
        except Exception as e:
            raise ConversionError(f"Failed to read PDF: {e}")

    async def convert(self, progress_callback=None) -> dict:
        """
        PDF → PPTX 转换。

        图片模式 (默认):
        1. 使用 PyMuPDF 逐页渲染为图片
        2. 创建 python-pptx Presentation
        3. 每页图片作为一张幻灯片（全页背景）

        可编辑模式 (v1.1 计划):
        1. 使用 PyMuPDF 提取文本块、图片
        2. 使用 python-pptx 创建幻灯片
        3. 将文本块映射为 pptx 文本框，图片嵌入
        """
        def _do_convert():
            try:
                # Step 1: 打开 PDF
                doc = fitz.open(str(self.input_path))
                page_count = len(doc)

                if page_count == 0:
                    raise ConversionError("PDF has no pages")

                if progress_callback:
                    progress_callback(0, "parsing", f"正在解析 {page_count} 页 PDF...")

                # Step 2: 创建 PPTX
                prs = Presentation()
                prs.slide_width = Inches(13.333)  # 16:9
                prs.slide_height = Inches(7.5)

                # 获取 PDF 页面尺寸比例
                first_page = doc[0]
                pdf_rect = first_page.rect
                page_ratio = pdf_rect.width / pdf_rect.height

                # Step 3: 逐页转换
                for page_idx in range(page_count):
                    page = doc[page_idx]

                    if progress_callback:
                        pct = int((page_idx + 1) / page_count * 90) + 5
                        progress_callback(
                            pct,
                            "converting",
                            f"正在转换第 {page_idx + 1}/{page_count} 页...",
                        )

                    if self.mode == "image":
                        self._add_image_slide(prs, page, page_ratio)

                # Step 4: 保存
                doc.close()
                prs.save(str(self.output_path))

                output_path = Path(str(self.output_path))
                output_size = output_path.stat().st_size

                if progress_callback:
                    progress_callback(100, "generating", "转换完成！")

                return {
                    "output_path": str(output_path),
                    "page_count": page_count,
                    "output_size": output_size,
                    "warnings": [],
                }

            except ConversionError:
                raise
            except Exception as e:
                logger.exception("PDF to PPTX conversion failed")
                raise ConversionError(f"Conversion failed: {e}")

        import asyncio
        return await asyncio.to_thread(_do_convert)

    def _add_image_slide(self, prs: Presentation, page, page_ratio: float):
        """将 PDF 页面渲染为图片，添加为幻灯片"""
        # 渲染页面为图片
        mat = fitz.Matrix(self.dpi / 72, self.dpi / 72)
        pix = page.get_pixmap(matrix=mat)
        img_data = pix.tobytes("png")

        # 创建空白幻灯片 (使用空白布局)
        blank_layout = prs.slide_layouts[6]  # blank
        slide = prs.slides.add_slide(blank_layout)

        # 将图片设置为幻灯片背景（居中填满）
        from pptx.util import Emu
        from io import BytesIO

        # 计算图片在幻灯片上的位置和大小（保持比例，居中）
        slide_w = prs.slide_width
        slide_h = prs.slide_height

        if page_ratio > slide_w / slide_h:
            # PDF 更宽 → 以幻灯片宽度为准
            img_w = slide_w
            img_h = int(slide_w / page_ratio)
        else:
            # PDF 更高 → 以幻灯片高度为准
            img_h = slide_h
            img_w = int(slide_h * page_ratio)

        left = (slide_w - img_w) // 2
        top = (slide_h - img_h) // 2

        slide.shapes.add_picture(
            BytesIO(img_data),
            left, top,
            img_w, img_h,
        )
```

### 4.3 进度回调机制设计

```
转换引擎 ──progress_callback()──→ 任务服务 ──ws_manager.send_progress()──→ 前端

回调参数: (current_page: int, stage: str, message: str)

阶段映射:
┌──────────┬────────────────────────────┬──────────────────────────────┐
│ 阶段     │ PDF→DOCX                    │ PDF→PPTX                    │
├──────────┼────────────────────────────┼──────────────────────────────┤
│ parsing  │ pdf2docx 初始化/解析 (0-20%)│ PyMuPDF 打开 PDF (0-5%)     │
│ converting│ 文档内容转换 (20-90%)        │ 逐页渲染图片 (5-95%)         │
│ generating│ 写入 DOCX 文件 (90-100%)    │ 保存 PPTX (95-100%)         │
└──────────┴────────────────────────────┴──────────────────────────────┘

进度计算:
- PDF→DOCX: 直接使用 pdf2docx 库的内置进度回调 (0-100%)
- PDF→PPTX: progress = int((current_page / total_pages) * 90) + 5
```

### 4.4 错误处理与重试策略

| 错误类型 | 处理方式 | 可重试 |
|---------|---------|--------|
| 加密 PDF | 立即失败，返回明确错误信息 | ❌ |
| 损坏 PDF | 立即失败 | ❌ |
| 内存不足 | 释放资源后重试 1 次 | ✅ (1次) |
| pdf2docx 内部异常 | 记录日志，捕获异常，重试 1 次 | ✅ (1次) |
| 输出文件为空 | 删除空文件，重试 1 次 | ✅ (1次) |
| 磁盘空间不足 | 立即失败 | ❌ |
| 超时 (>5min 单文件) | 取消任务 | ❌ |
| 未知异常 | 记录完整 traceback，返回通用错误 | ❌ |

**重试实现**:

```python
import asyncio

MAX_RETRIES = 1

async def execute_with_retry(
    engine: BaseConvertEngine,
    progress_callback=None,
) -> dict:
    """带重试的转换执行"""
    last_error = None
    for attempt in range(1 + MAX_RETRIES):
        try:
            return await engine.convert(progress_callback=progress_callback)
        except ConversionError as e:
            last_error = e
            if attempt < MAX_RETRIES and e.code in ("MEMORY_ERROR", "EMPTY_OUTPUT"):
                logger.warning(f"Retry {attempt + 1} for task: {e.message}")
                await asyncio.sleep(1)
            else:
                raise
    raise last_error
```

---

## 5. API 详细设计

### 5.1 完整 API 端点列表

#### POST /api/v1/convert — 提交转换任务

| 属性 | 值 |
|------|-----|
| **URL** | `/api/v1/convert` |
| **方法** | `POST` |
| **Content-Type** | `multipart/form-data` |
| **描述** | 上传 PDF 并创建转换任务 |

**请求参数**:

| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| `file` | File (binary) | ✅ | PDF 文件，≤50MB |
| `target_format` | string | ✅ | `"docx"` 或 `"pptx"` |

**响应**:

| 状态码 | 描述 | Body |
|--------|------|------|
| `201 Created` | 任务创建成功 | `{"task": TaskResponse}` |
| `400 Bad Request` | 参数校验失败 | `{"error": {"code": "...", "message": "..."}}` |
| `413 Payload Too Large` | 文件超过 50MB | `{"error": {"code": "FILE_TOO_LARGE", "message": "..."}}` |
| `429 Too Many Requests` | 速率限制 | `{"error": {"code": "RATE_LIMITED", "message": "..."}}` |
| `500 Internal Server Error` | 服务端异常 | `{"error": {"code": "INTERNAL_ERROR", "message": "..."}}` |

**处理流程**:
1. 校验文件类型（magic bytes `%PDF-` + 扩展名 `.pdf`）
2. 校验文件大小 ≤ 50MB
3. 生成 `task_id` (UUID hex)
4. 保存文件到 `data/uploads/{task_id}/{filename}`
5. 使用 PyMuPDF 获取页数
6. 创建 `ConversionTask` 记录 (status=pending)
7. 提交转换任务到后台（asyncio.create_task）
8. 返回 201 + task 信息

---

#### GET /api/v1/tasks/{task_id} — 查询任务状态

| 属性 | 值 |
|------|-----|
| **URL** | `/api/v1/tasks/{task_id}` |
| **方法** | `GET` |
| **描述** | 查询单个转换任务的状态和进度 |

**路径参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `task_id` | string | 任务 UUID |

**响应**:

| 状态码 | 描述 | Body |
|--------|------|------|
| `200 OK` | 成功 | `{"task": TaskResponse}` |
| `404 Not Found` | 任务不存在 | `{"error": {"code": "TASK_NOT_FOUND", ...}}` |

---

#### GET /api/v1/tasks — 任务历史列表

| 属性 | 值 |
|------|-----|
| **URL** | `/api/v1/tasks` |
| **方法** | `GET` |
| **描述** | 分页查询任务历史 |

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| `status` | string | ❌ | - | 过滤: `pending`/`processing`/`completed`/`failed` |
| `limit` | int | ❌ | 20 | 返回数量 (1-100) |
| `offset` | int | ❌ | 0 | 偏移量 |

**响应**:

| 状态码 | Body |
|--------|------|
| `200 OK` | `{"tasks": [TaskResponse, ...], "total": 42, "limit": 20, "offset": 0}` |

---

#### GET /api/v1/tasks/{task_id}/download — 下载转换结果

| 属性 | 值 |
|------|-----|
| **URL** | `/api/v1/tasks/{task_id}/download` |
| **方法** | `GET` |
| **描述** | 下载转换后的文件 |

**响应**:

| 状态码 | 描述 |
|--------|------|
| `200 OK` | `Content-Type: application/vnd.openxmlformats-...` + `Content-Disposition: attachment; filename="..."` |
| `404 Not Found` | 任务不存在 |
| `410 Gone` | 文件已过期清理 |

---

#### DELETE /api/v1/tasks/{task_id} — 删除任务

| 属性 | 值 |
|------|-----|
| **URL** | `/api/v1/tasks/{task_id}` |
| **方法** | `DELETE` |
| **描述** | 删除任务及关联文件 |

**响应**:

| 状态码 | 描述 |
|--------|------|
| `204 No Content` | 删除成功 |
| `404 Not Found` | 任务不存在 |

---

#### GET /api/v1/health — 健康检查

| 属性 | 值 |
|------|-----|
| **URL** | `/api/v1/health` |
| **方法** | `GET` |
| **描述** | 服务健康状态 |

**响应**:

```json
{
  "status": "ok",
  "version": "1.0.0"
}
```

---

#### POST /api/v1/convert/batch — 批量转换 (可选)

| 属性 | 值 |
|------|-----|
| **URL** | `/api/v1/convert/batch` |
| **方法** | `POST` |
| **Content-Type** | `multipart/form-data` |
| **描述** | 批量上传 PDF 并创建转换任务 |

**请求参数**:

| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| `files` | File[] (binary) | ✅ | PDF 文件列表 (2-10 个) |
| `target_format` | string | ✅ | 统一目标格式 `"docx"` 或 `"pptx"` |

**响应**:

```json
{
  "tasks": [
    {"task": TaskResponse},
    {"task": TaskResponse}
  ]
}
```

**前端实际使用**: 前端批量转换可发送多次 `POST /api/v1/convert` (每个文件一次)，或使用此 batch 端点。两者均支持。

---

#### GET /api/v1/tasks/batch-download — 批量打包下载 (可选)

| 属性 | 值 |
|------|-----|
| **URL** | `/api/v1/tasks/batch-download` |
| **方法** | `GET` |
| **描述** | 将多个已完成任务的结果打包为 ZIP 下载 |

**查询参数**:

| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| `task_ids` | string | ✅ | 逗号分隔的任务 ID 列表 |

**响应**:

| 状态码 | Body |
|--------|------|
| `200 OK` | `Content-Type: application/zip` + `Content-Disposition: attachment; filename="conversions.zip"` |
| `400 Bad Request` | 部分任务未完成或不存在 |

---

#### GET /api/v1/tasks/{task_id}/thumbnail — 获取缩略图

| 属性 | 值 |
|------|-----|
| **URL** | `/api/v1/tasks/{task_id}/thumbnail` |
| **方法** | `GET` |
| **描述** | 获取 PDF 第一页缩略图 |

**响应**:

| 状态码 | Body |
|--------|------|
| `200 OK` | `Content-Type: image/png`，返回 PDF 第一页缩略图 (宽 300px) |
| `404 Not Found` | 任务不存在 |

---

### 5.2 WebSocket 协议设计

**端点**: `ws://{host}/ws/progress/{task_id}`

#### 客户端 → 服务端

| 消息 | 描述 |
|------|------|
| `"ping"` | 心跳保活 |
| `{"action": "subscribe"}` | 订阅进度 (连接时自动订阅) |

#### 服务端 → 客户端

**进度更新**:
```json
{
  "type": "progress",
  "task_id": "a1b2c3d4...",
  "status": "processing",
  "progress": 45,
  "stage": "converting",
  "message": "正在转换第 5/12 页..."
}
```

**转换完成**:
```json
{
  "type": "complete",
  "task_id": "a1b2c3d4...",
  "status": "completed",
  "progress": 100,
  "output_filename": "report.docx",
  "download_url": "/api/v1/tasks/a1b2c3d4.../download"
}
```

**转换失败**:
```json
{
  "type": "error",
  "task_id": "a1b2c3d4...",
  "status": "failed",
  "error": "PDF is encrypted and cannot be converted"
}
```

#### 事件类型汇总

| type | status | 触发时机 |
|------|--------|---------|
| `progress` | `processing` | 转换过程中进度变化时 |
| `complete` | `completed` | 转换成功完成时 |
| `error` | `failed` | 转换失败时 |

### 5.3 文件上传/下载流程

#### 上传流程

```
1. 前端选择/拖拽 PDF 文件
2. 前端校验: 文件类型 (.pdf 扩展名)、大小 (≤50MB)、数量 (≤10)
3. 前端构造 FormData (file + target_format)
4. POST /api/v1/convert (multipart/form-data)
5. 后端校验: Magic Bytes (%PDF-)、大小、格式
6. 后端保存到 data/uploads/{task_id}/{filename}
7. 后端提取 PDF 页数 (PyMuPDF)
8. 后端创建数据库记录
9. 后端启动异步转换任务
10. 返回 201 + task 信息
11. 前端连接 WebSocket: ws://host/ws/progress/{task_id}
```

#### 下载流程

```
1. 转换完成 (WebSocket complete 事件)
2. 前端显示下载按钮，URL = download_url
3. 用户点击下载
4. GET /api/v1/tasks/{task_id}/download
5. 后端校验: 任务存在 + 状态 completed + 文件未过期
6. 后端返回 FileResponse (streaming)
7. 浏览器触发文件保存
```

#### 批量下载流程

```
1. 所有任务完成
2. 前端收集所有已完成任务的 task_id
3. GET /api/v1/tasks/batch-download?task_ids=id1,id2,id3
4. 后端遍历任务，收集输出文件
5. 后端在内存中创建 ZIP (使用 zipfile, streaming via generator)
6. 返回 StreamingResponse (application/zip)
7. 浏览器触发 ZIP 文件保存
```

---

## 6. 数据库设计

### 6.1 完整表结构 (DDL)

```sql
-- SQLite DDL
-- 注意: SQLite 不支持 ALTER TABLE ADD CONSTRAINT，约束在 CREATE TABLE 时定义

CREATE TABLE IF NOT EXISTS conversion_tasks (
    id                  TEXT PRIMARY KEY,
    original_filename   TEXT    NOT NULL,
    original_file_path  TEXT    NOT NULL,
    output_filename     TEXT,
    output_file_path    TEXT,
    target_format       TEXT    NOT NULL,
    status              TEXT    NOT NULL DEFAULT 'pending',
    progress            INTEGER NOT NULL DEFAULT 0,
    page_count          INTEGER,
    file_size           INTEGER NOT NULL,
    error_message       TEXT,
    created_at          TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at          TEXT    NOT NULL DEFAULT (datetime('now')),
    completed_at        TEXT,
    expires_at          TEXT    NOT NULL,

    -- CHECK 约束
    CONSTRAINT ck_target_format CHECK (target_format IN ('docx', 'pptx')),
    CONSTRAINT ck_status         CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    CONSTRAINT ck_progress       CHECK (progress >= 0 AND progress <= 100)
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_tasks_status      ON conversion_tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at   ON conversion_tasks(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_tasks_expires_at   ON conversion_tasks(expires_at);
```

### 6.2 索引设计

| 索引名 | 字段 | 类型 | 用途 |
|--------|------|------|------|
| `PRIMARY KEY` | `id` | 主键索引 | 任务查找 (O(1)) |
| `idx_tasks_status` | `status` | 普通索引 | 按状态过滤任务列表 |
| `idx_tasks_created_at` | `created_at DESC` | 普通索引 | 按时间倒序排列历史记录 |
| `idx_tasks_expires_at` | `expires_at` | 普通索引 | 过期文件清理查询 |

### 6.3 数据清理策略

| 清理类型 | 频率 | 保留策略 | 实现方式 |
|---------|------|---------|---------|
| 文件清理 | 每小时 | 上传/输出文件保留 24 小时 | APScheduler 定时任务 + `cleanup_expired_files()` |
| 数据库记录 | 每天凌晨 | completed/failed 记录保留 7 天 | `DELETE FROM conversion_tasks WHERE status IN ('completed','failed') AND updated_at < datetime('now', '-7 days')` |
| pending/processing 僵尸任务 | 每小时 | 超过 30 分钟标记为 failed | `UPDATE conversion_tasks SET status='failed', error_message='Task timed out' WHERE status IN ('pending','processing') AND updated_at < datetime('now', '-30 minutes')` |

---

## 7. 文件存储设计

### 7.1 目录结构

```
data/
├── uploads/                    # 上传的原始 PDF 文件
│   ├── a1b2c3d4e5f67890/       # {task_id}/
│   │   └── report.pdf
│   └── f1e2d3c4b5a67890/
│       └── slides.pdf
├── outputs/                    # 转换后的输出文件
│   ├── a1b2c3d4e5f67890/
│   │   └── report.docx
│   └── f1e2d3c4b5a67890/
│       └── slides.pptx
├── thumbnails/                 # PDF 缩略图 (可选)
│   ├── a1b2c3d4e5f67890.png
│   └── f1e2d3c4b5a67890.png
└── converter.db                # SQLite 数据库文件
```

### 7.2 文件命名规则

| 文件类型 | 命名规则 | 示例 |
|---------|---------|------|
| 上传目录 | `uploads/{task_id}/` | `uploads/a1b2c3d4e5f67890/` |
| 上传文件 | 保留原始文件名 | `uploads/a1b2c3d4e5f67890/report.pdf` |
| 输出目录 | `outputs/{task_id}/` | `outputs/a1b2c3d4e5f67890/` |
| 输出文件 | 原始文件名去掉 .pdf + 目标扩展名 | `report.docx`, `slides.pptx` |
| 缩略图 | `thumbnails/{task_id}.png` | `thumbnails/a1b2c3d4e5f67890.png` |

**文件名安全处理**:
- 上传文件名通过 `werkzeug.utils.secure_filename` 或自定义函数处理
- 移除路径分隔符、特殊字符、前导/尾随空格
- 保留原始文件名用于下载时的 `Content-Disposition` (存储在数据库中)

```python
import re

def secure_filename(filename: str) -> str:
    """安全化文件名，防止路径穿越"""
    # 只保留文件名部分 (去掉路径)
    filename = Path(filename).name
    # 替换危险字符
    filename = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', filename)
    # 限制长度
    name, ext = Path(filename).stem, Path(filename).suffix.lower()
    name = name[:200]
    # 确保有扩展名
    if not ext:
        ext = '.pdf'
    return f"{name}{ext}"
```

### 7.3 清理策略

见 [6.3 数据清理策略](#63-数据清理策略)。

清理流程:
1. 定时任务每小时执行一次
2. 遍历 `uploads/` 和 `outputs/` 下所有 `{task_id}/` 子目录
3. 检查目录创建时间是否超过 24 小时
4. 超过则递归删除整个子目录
5. 同时删除对应的 `thumbnails/{task_id}.png`
6. 更新数据库记录状态 (output_file_path 置空)
7. 记录清理日志

---

## 8. 部署架构设计

### 8.1 Docker 镜像设计

#### 前端 Dockerfile

```dockerfile
# frontend/Dockerfile
# Stage 1: Build
FROM node:20-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm ci

COPY . .
RUN npm run build

# Stage 2: Serve
FROM nginx:alpine

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

#### 后端 Dockerfile

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# 系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 应用代码
COPY . .

# 创建数据目录
RUN mkdir -p /app/data/uploads /app/data/outputs /app/data/thumbnails

# 非特权用户
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
```

> **注意**: 使用 `--workers 1`，因为转换任务使用 `asyncio.to_thread` 线程池，多 worker 会导致竞争。如需更高并发，可部署多个实例 + 负载均衡。

### 8.2 Docker Compose 编排

```yaml
# docker-compose.yml
version: "3.9"

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: pdf-converter-backend
    restart: unless-stopped
    environment:
      - DATABASE_URL=sqlite:///data/converter.db
      - DATA_DIR=/app/data
      - MAX_FILE_SIZE=52428800
      - CORS_ORIGINS=["*"]
      - LOG_LEVEL=INFO
      - FILE_RETENTION_HOURS=24
      - DB_RETENTION_DAYS=7
    volumes:
      - converter-data:/app/data
    networks:
      - converter-net
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/health"]
      interval: 30s
      timeout: 5s
      retries: 3

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: pdf-converter-frontend
    restart: unless-stopped
    ports:
      - "80:80"
    depends_on:
      backend:
        condition: service_healthy
    networks:
      - converter-net

volumes:
  converter-data:
    driver: local

networks:
  converter-net:
    driver: bridge
```

### 8.3 Nginx 配置

```nginx
# nginx/default.conf (前端容器内)
server {
    listen 80;
    server_name _;

    client_max_body_size 60M;  # 略大于 50MB 上传限制，留余量

    # 前端静态文件
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;

        # 静态资源缓存
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff2?)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }

    # API 反向代理
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # 上传超时
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;

        # 文件下载缓冲
        proxy_buffering on;
        proxy_buffer_size 128k;
        proxy_buffers 4 256k;
    }

    # WebSocket 反向代理
    location /ws/ {
        proxy_pass http://backend:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;

        # WebSocket 超时 (长连接)
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }

    # Gzip 压缩
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml;
    gzip_min_length 1024;
}
```

### 8.4 环境变量配置

```bash
# .env.example

# === 应用配置 ===
APP_NAME=PDF Converter
APP_VERSION=1.0.0
LOG_LEVEL=INFO                # DEBUG | INFO | WARNING | ERROR

# === 数据库 ===
DATABASE_URL=sqlite:///data/converter.db

# === 文件存储 ===
DATA_DIR=/app/data            # 文件存储根目录
MAX_FILE_SIZE=52428800        # 50MB (bytes)
MAX_BATCH_SIZE=10             # 批量上传最大文件数

# === 文件清理 ===
FILE_RETENTION_HOURS=24       # 上传/输出文件保留时间
DB_RETENTION_DAYS=7           # 数据库记录保留时间
CLEANUP_INTERVAL_HOURS=1      # 清理任务执行间隔

# === CORS ===
CORS_ORIGINS=["*"]            # 允许的来源 (生产环境应指定域名)

# === 速率限制 ===
RATE_LIMIT_MAX_REQUESTS=30    # 每分钟最大请求数
RATE_LIMIT_WINDOW_SECONDS=60

# === 转换引擎 ===
PPTX_IMAGE_DPI=200            # PPTX 图片模式 DPI
CONVERSION_TIMEOUT=300        # 单文件转换超时 (秒)
```

**Pydantic Settings 加载**:

```python
# core/config.py
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    app_name: str = "PDF Converter"
    app_version: str = "1.0.0"
    log_level: str = "INFO"

    # Database
    database_url: str = "sqlite:///data/converter.db"

    # File Storage
    data_dir: str = "/app/data"
    max_file_size: int = 50 * 1024 * 1024  # 50MB
    max_batch_size: int = 10

    # Cleanup
    file_retention_hours: int = 24
    db_retention_days: int = 7
    cleanup_interval_hours: int = 1

    # CORS
    cors_origins: List[str] = ["*"]

    # Rate Limit
    rate_limit_max_requests: int = 30
    rate_limit_window_seconds: int = 60

    # Conversion Engine
    pptx_image_dpi: int = 200
    conversion_timeout: int = 300  # 5 minutes

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
```

---

## 9. 安全设计

### 9.1 文件上传安全

#### 类型校验

```python
async def validate_upload(file: UploadFile, settings: Settings) -> None:
    """多层文件类型校验"""
    # 第 1 层: 扩展名校验
    if not file.filename.lower().endswith('.pdf'):
        raise InvalidFileError("Only PDF files are accepted")

    # 第 2 层: Content-Type 校验
    if file.content_type and file.content_type not in (
        'application/pdf',
        'application/x-pdf',
    ):
        raise InvalidFileError("Invalid content type")

    # 第 3 层: Magic Bytes 校验 (最可靠)
    header = await file.read(5)
    await file.seek(0)  # 重置文件指针
    if header[:4] != b'%PDF-':
        raise InvalidFileError(
            "File does not appear to be a valid PDF",
            details="Magic bytes mismatch",
        )
```

#### 大小限制

```python
# FastAPI 依赖注入
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

async def check_file_size(file: UploadFile) -> None:
    # 方式 1: Content-Length header (快速预检，不一定可靠)
    content_length = file.headers.get('content-length')
    if content_length and int(content_length) > MAX_FILE_SIZE:
        raise FileTooLargeError(f"File too large (max {MAX_FILE_SIZE // 1024 // 1024}MB)")

    # 方式 2: 实际读取时计数 (可靠)
    total_size = 0
    chunk_size = 1024 * 1024  # 1MB chunks
    chunks = []
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total_size += len(chunk)
        if total_size > MAX_FILE_SIZE:
            raise FileTooLargeError(f"File too large (max {MAX_FILE_SIZE // 1024 // 1024}MB)")
        chunks.append(chunk)
    await file.seek(0)
```

#### 路径穿越防护

```python
from pathlib import Path

SAFE_DIR = Path("/app/data")

def safe_path(base_dir: Path, relative_path: str) -> Path:
    """确保路径在安全目录内"""
    # 解析为绝对路径
    resolved = (base_dir / relative_path).resolve()
    # 检查是否在 base_dir 内
    if not str(resolved).startswith(str(base_dir.resolve())):
        raise ValueError("Path traversal detected")
    return resolved

# 文件名安全化
# 使用 secure_filename() 移除路径分隔符和特殊字符
# task_id 由服务端生成 (UUID hex)，不接受用户输入
```

### 9.2 输入验证

| 验证点 | 校验规则 | 实现方式 |
|--------|---------|---------|
| `target_format` | 必须为 `docx` 或 `pptx` | Pydantic Literal type |
| `task_id` | 32 位十六进制字符串 | Pydantic `pattern=r'^[0-9a-f]{32}$'` |
| `limit` | 1-100 整数 | Pydantic `ge=1, le=100` |
| `offset` | ≥0 整数 | Pydantic `ge=0` |
| `status` | 枚举值 | Pydantic Literal |
| `task_ids` (batch) | 逗号分隔的合法 task_id | 自定义 validator |
| 文件名 | 长度 ≤512，无特殊字符 | `secure_filename()` |

### 9.3 Rate Limiting

**策略**: 基于客户端 IP 的滑动窗口限流

| 限流维度 | 限制 | 目的 |
|---------|------|------|
| 全局请求 | 30 次/分钟/IP | 防止 API 滥用 |
| 文件上传 | 5 次/分钟/IP | 防止磁盘耗尽 |
| 转换任务 | 1 个并发/IP | 保护 CPU 资源 |
| WebSocket 连接 | 10 个/IP | 防止连接耗尽 |

**实现**: 基于 `collections.defaultdict` 的内存滑动窗口 (见 [3.6 中间件设计](#36-中间件设计))

> **注意**: 单实例内存限流在重启后重置。如需持久化限流，可升级为 Redis (生产环境建议)。

### 9.4 CORS 策略

| 环境 | 配置 | 说明 |
|------|------|------|
| **开发** | `allow_origins=["*"]` | 前后端不同端口，允许所有来源 |
| **生产 (同域部署)** | `allow_origins=["https://converter.example.com"]` | 仅允许指定域名 |
| **生产 (API 独立部署)** | `allow_origins=["https://app.example.com", "https://api.example.com"]` | 多域名白名单 |

**允许的方法**: `GET`, `POST`, `DELETE`
**允许的头**: `*`
**允许凭证**: `true`
**预检缓存**: `max_age=600` (10 分钟)

### 9.5 其他安全措施

| 措施 | 描述 |
|------|------|
| **非特权运行** | Docker 容器使用 `appuser` 非 root 用户运行 |
| **依赖锁定** | `requirements.txt` 使用固定版本号，`package-lock.json` 锁定前端依赖 |
| **日志脱敏** | 日志中不输出文件内容，仅记录文件名和大小 |
| **错误信息** | 生产环境不暴露 stack trace，仅返回通用错误信息 |
| **HTTP 头** | Nginx 添加 `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Content-Security-Policy` |
| **SQLite** | 数据库文件存储在 Docker volume 中，不暴露给外部 |
| **超时保护** | 单文件转换超时 5 分钟，WebSocket 心跳超时自动断开 |

---

## 10. 内部实现流程图

### 10.1 单文件转换完整流程

```mermaid
sequenceDiagram
    participant U as 用户浏览器
    participant N as Nginx
    participant A as FastAPI
    participant DB as SQLite
    participant FS as 文件系统
    participant WS as WebSocket
    participant CE as 转换引擎

    U->>N: POST /api/v1/convert<br/>(multipart/form-data)
    N->>A: 代理请求
    
    A->>A: 校验文件类型 (magic bytes)
    A->>A: 校验文件大小 (≤50MB)
    A->>A: 生成 task_id (UUID)
    A->>FS: 保存 PDF 到 uploads/{task_id}/
    A->>A: PyMuPDF 提取页数
    A->>DB: INSERT ConversionTask (status=pending)
    A->>A: asyncio.create_task(run_conversion)
    A-->>N: 201 {task: {...}}
    N-->>U: 201 Created

    U->>N: WebSocket 连接 ws://host/ws/progress/{task_id}
    N->>WS: 代理升级
    WS-->>U: 连接建立

    Note over A,CE: 异步任务开始
    A->>DB: UPDATE status=processing
    A->>WS: {type: "progress", progress: 0, stage: "parsing"}
    WS-->>U: 进度: 0% 解析中...

    A->>CE: engine.convert(progress_callback)
    CE-->>A: progress_callback(30, "converting", "转换第3页...")
    A->>WS: {type: "progress", progress: 30}
    WS-->>U: 进度: 30% 转换中...

    CE-->>A: progress_callback(80, "converting", "转换第8页...")
    A->>WS: {type: "progress", progress: 80}
    WS-->>U: 进度: 80% 转换中...

    CE-->>A: 返回结果 {output_path, page_count, output_size}
    A->>FS: 输出文件已保存到 outputs/{task_id}/
    A->>DB: UPDATE status=completed, progress=100
    A->>WS: {type: "complete", download_url: "..."}
    WS-->>U: ✅ 转换完成！

    U->>N: GET /api/v1/tasks/{task_id}/download
    N->>A: 代理请求
    A->>DB: 查询任务 (校验 completed + 未过期)
    A->>FS: 读取输出文件
    A-->>N: FileResponse (application/octet-stream)
    N-->>U: 下载文件
```

### 10.2 批量转换流程

```mermaid
sequenceDiagram
    participant U as 用户浏览器
    participant A as FastAPI
    participant DB as SQLite
    participant CE as 转换引擎
    participant WS as WebSocket Manager

    Note over U,A: 用户选择 3 个 PDF 文件

    par 并发上传
        U->>A: POST /convert (file1.pdf → docx)
        A-->>U: 201 {task: id_1}
    and
        U->>A: POST /convert (file2.pdf → pptx)
        A-->>U: 201 {task: id_2}
    and
        U->>A: POST /convert (file3.pdf → docx)
        A-->>U: 201 {task: id_3}
    end

    Note over U,A: 前端为每个 task 建立 WebSocket 连接

    U->>A: WS connect /ws/progress/{id_1}
    U->>A: WS connect /ws/progress/{id_2}
    U->>A: WS connect /ws/progress/{id_3}

    Note over A,CE: 任务串行执行 (单线程池)
    A->>CE: 转换 task_1 (file1.pdf → docx)
    CE-->>A: 完成 → WS push complete {id_1}
    A->>CE: 转换 task_2 (file2.pdf → pptx)
    CE-->>A: 完成 → WS push complete {id_2}
    A->>CE: 转换 task_3 (file3.pdf → docx)
    CE-->>A: 完成 → WS push complete {id_3}

    Note over U: 全部完成
    U->>A: GET /api/v1/tasks/batch-download?task_ids=id_1,id_2,id_3
    A-->>U: 200 ZIP 文件
```

### 10.3 WebSocket 进度推送流程

```mermaid
sequenceDiagram
    participant FE as 前端<br/>(useWebSocket hook)
    participant WS as Nginx<br/>(WebSocket Proxy)
    participant WM as WebSocket<br/>Manager
    participant TS as TaskService<br/>(异步任务)
    participant CE as 转换引擎

    FE->>WS: 连接 ws://host/ws/progress/{task_id}
    WS->>WM: 代理连接
    WM->>WM: connections[task_id].add(ws)
    WM-->>WS: 连接已建立
    WS-->>FE: 连接成功

    Note over TS,CE: 转换进行中
    CE->>TS: progress_callback(45, "converting", "转换第5页...")
    TS->>WM: send_progress(task_id, 45, "converting", "...")
    WM->>WM: 遍历 connections[task_id]
    WM-->>WS: send_json({type: "progress", progress: 45, ...})
    WS-->>FE: onMessage → 更新 Zustand store

    Note over FE: UI 进度条更新为 45%

    CE->>TS: 转换完成
    TS->>WM: send_complete(task_id, filename, url)
    WM-->>WS: {type: "complete", download_url: "..."}
    WS-->>FE: onComplete → 显示下载按钮

    Note over FE,WS: 断线重连机制
    FE->>WS: 连接中断
    FE->>FE: 2s 后重连
    FE->>WS: 重新连接
    WS->>WM: 代理连接
    Note over TS: 如果任务已完成, 发送当前状态快照
    WM-->>WS: 立即推送当前进度
```

### 10.4 文件清理流程

```mermaid
flowchart TD
    Start[APScheduler<br/>每小时触发] --> CalcExpire[计算过期时间<br/>now - 24h]
    CalcExpire --> ScanUploads[扫描 data/uploads/]
    ScanUploads --> ScanOutputs[扫描 data/outputs/]
    ScanOutputs --> CheckMTime{目录 mtime > 24h?}
    CheckMtime -->|Yes| DeleteDir[递归删除目录]
    CheckMtime -->|No| NextDir[下一个目录]
    DeleteDir --> NextDir
    NextDir --> CheckMtime
    NextDir --> CleanThumbnails[扫描 data/thumbnails/<br/>删除对应的 task_id.png]
    CleanThumbnails --> UpdateDB[UPDATE tasks<br/>SET output_file_path=NULL<br/>WHERE expires_at < now]
    UpdateDB --> CleanZombie[清理僵尸任务<br/>pending/processing > 30min<br/>→ status=failed]
    CleanZombie --> LogStats[记录清理统计<br/>日志输出]
    LogStats --> End[完成]

    style Start fill:#e1f5fe
    style End fill:#c8e6c9
    style DeleteDir fill:#ffcdd2
    style CleanZombie fill:#fff9c4
```

---

## 附录 A: 引擎注册表设计

```python
# engines/registry.py
from typing import Dict, Type
from app.engines.base import BaseConvertEngine
from app.engines.pdf_to_docx import PdfToDocxEngine
from app.engines.pdf_to_pptx import PdfToPptxEngine


class EngineRegistry:
    """转换引擎注册表 — 可插拔设计"""

    _engines: Dict[str, Type[BaseConvertEngine]] = {
        "docx": PdfToDocxEngine,
        "pptx": PdfToPptxEngine,
    }

    @classmethod
    def register(cls, format: str, engine: Type[BaseConvertEngine]):
        """注册新的转换引擎"""
        cls._engines[format] = engine

    @classmethod
    def get_engine(
        cls, format: str, input_path, output_path, **kwargs
    ) -> BaseConvertEngine:
        """获取转换引擎实例"""
        engine_cls = cls._engines.get(format)
        if not engine_cls:
            raise ValueError(f"No engine registered for format: {format}")
        return engine_cls(input_path=input_path, output_path=output_path, **kwargs)

    @classmethod
    def supported_formats(cls) -> list[str]:
        return list(cls._engines.keys())
```

> **扩展性**: v1.1 新增格式（如 Excel、图片）只需实现新的 `BaseConvertEngine` 子类并注册到 `EngineRegistry`，无需修改现有代码。

---

## 附录 B: Python 依赖清单

```txt
# requirements.txt
# Web Framework
fastapi>=0.110.0
uvicorn[standard]>=0.29.0
python-multipart>=0.0.9
websockets>=12.0

# Database
sqlalchemy>=2.0.0
alembic>=1.13.0

# PDF Processing
pdf2docx>=0.5.8
PyMuPDF>=1.24.0
python-pptx>=0.6.23
Pillow>=10.0.0

# Scheduling
apscheduler>=3.10.0

# Config
pydantic-settings>=2.2.0

# Dev
pytest>=8.0.0
pytest-asyncio>=0.23.0
httpx>=0.27.0
```

---

*架构设计文档 v1.0.0 — 完成*