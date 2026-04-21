# BUG-002: CORS 配置使用通配符

## 摘要
CORS 配置默认允许所有来源 (`*`)，允许任意网站跨域访问 API。

## 严重级别
HIGH (安全)

## 影响
生产环境中任何网站都可以通过 JavaScript 访问 API，存在 CSRF 风险。

## 根因
`backend/app/core/config.py:38`:
```python
cors_origins: List[str] = ["*"]
```

## 修复方案
```python
# 修改默认值
cors_origins: List[str] = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://localhost:8000",
]
```
或在 `.env` 文件中覆盖：
```
CORS_ORIGINS=["http://your-frontend-domain.com"]
```

## 文件
- `backend/app/core/config.py:38`
- `backend/app/middleware/cors.py`
