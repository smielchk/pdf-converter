# PDF Converter

> 在线 PDF 转 Word / PPT 转换平台

将 PDF 文件快速转换为 Word 文档或 PowerPoint 演示文稿，支持实时进度追踪和批量处理。

## ✨ 功能特性

- **PDF → Word** — 基于 `pdf2docx` 的高保真转换，保留排版、表格和图片
- **PDF → PPT** — 提取 PDF 页面为 PPT 幻灯片，支持按页或按视觉分块
- **实时进度** — WebSocket 推送转换状态，前端进度条实时更新
- **批量处理** — 一次上传多个文件，并行转换
- **PDF 预览** — 基于浏览器内 PDF.js 预览上传和转换结果
- **历史记录** — 转换记录管理，支持重新下载

## 🛠 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | React 18 · TypeScript · Vite · Tailwind CSS · Zustand · PDF.js |
| 后端 | Python 3.11 · FastAPI · Uvicorn · SQLAlchemy · Alembic |
| 转换引擎 | pdf2docx · PyMuPDF · python-pptx · Pillow |
| 部署 | Docker · Docker Compose · Nginx |

## 🚀 快速开始

### 方式一：Docker 部署（推荐）

```bash
# 1. 克隆项目
git clone <repo-url> pdf-converter && cd pdf-converter

# 2. 配置环境变量
cp .env.example .env
# 按需编辑 .env

# 3. 启动
docker compose up -d

# 4. 访问
open http://localhost
```

### 方式二：本地开发

**后端：**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# 初始化数据库
alembic upgrade head
# 启动
uvicorn app.main:app --reload --port 8000
```

**前端：**

```bash
cd frontend
npm install
npm run dev
```

前端默认运行在 `http://localhost:5173`，会自动代理 API 到后端 8000 端口。

### 使用 Makefile

```bash
make dev    # 启动本地开发（前后端）
make build  # Docker 镜像构建
make up     # Docker Compose 启动
make down   # 停止所有服务
make clean  # 清理数据和卷
make lint   # 代码检查
```

## ⚙️ 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `APP_NAME` | `PDF Converter` | 应用名称 |
| `LOG_LEVEL` | `INFO` | 日志级别 (DEBUG/INFO/WARNING/ERROR) |
| `DATABASE_URL` | `sqlite+aiosqlite:///data/converter.db` | 数据库连接 |
| `DATA_DIR` | `/app/data` | 文件存储根目录 |
| `MAX_FILE_SIZE` | `52428800` | 最大上传 50MB (bytes) |
| `MAX_BATCH_SIZE` | `10` | 批量上传最大文件数 |
| `FILE_RETENTION_HOURS` | `24` | 文件保留时间 (小时) |
| `DB_RETENTION_DAYS` | `7` | 数据库记录保留天数 |
| `CLEANUP_INTERVAL_HOURS` | `1` | 清理任务间隔 (小时) |
| `CORS_ORIGINS` | `["*"]` | 允许的跨域来源 |
| `RATE_LIMIT_MAX_REQUESTS` | `30` | 每分钟最大请求数 |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | 速率限制窗口 (秒) |
| `PPTX_IMAGE_DPI` | `200` | PPTX 图片模式 DPI |
| `CONVERSION_TIMEOUT` | `300` | 转换超时 (秒) |
| `PORT` | `80` | Nginx 映射端口 |

## 📖 API 文档

服务启动后访问：
- Swagger UI: `http://localhost/api/v1/docs`
- ReDoc: `http://localhost/api/v1/redoc`

## 📁 目录结构

```
pdf-converter/
├── backend/
│   ├── app/
│   │   ├── api/           # API 路由
│   │   ├── core/          # 配置、安全
│   │   ├── engines/       # 转换引擎
│   │   ├── models/        # SQLAlchemy 模型
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # 业务逻辑
│   │   ├── ws/            # WebSocket 管理
│   │   └── main.py        # FastAPI 入口
│   ├── alembic/           # 数据库迁移
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/    # React 组件
│   │   ├── pages/         # 页面
│   │   ├── services/      # API 客户端
│   │   └── store/         # Zustand 状态
│   ├── package.json
│   └── Dockerfile
├── nginx/
│   └── default.conf       # Nginx 配置
├── data/                  # SQLite + 文件存储 (挂载卷)
├── docker-compose.yml
├── .env.example
├── Makefile
└── README.md
```

## 📄 License

MIT
