# BUG-003: 自定义异常响应格式不一致

## 问题描述
`TaskNotFoundError` (继承 `AppError`) 通过全局异常处理器返回 `{"error":{"code":"TASK_NOT_FOUND","message":"..."}}`，
但 FastAPI 默认的 404 处理（如路由不存在）返回 `{"detail":"Not Found"}`，
导致客户端需要处理两种不同的错误格式。

## 严重级别
HIGH

## 定位
- `core/exceptions.py` — AppError 层级定义
- `middleware/error_handler.py:20` — 全局 catch-all handler
- REL_003 测试失败确认

## Root Cause
全局 `Exception` handler 正确地将未处理异常转为统一格式，
但 FastAPI 的 Starlette 默认 404 handler 在 AppError handler 之前触发，
对于非 `AppError` 的 404（如访问不存在的路由）使用默认格式。

## 修复建议
在 `middleware/error_handler.py` 中添加对 Starlette 默认异常的处理，
或将 TaskNotFoundError 的处理逻辑确保覆盖所有 404 路径。

```python
# 方案: 在 register_exception_handlers 中也注册 Starlette HTTPException
from starlette.exceptions import HTTPException

async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": "HTTP_ERROR", "message": exc.detail}}
    )

def register_exception_handlers(app):
    app.add_exception_handler(HTTPException, http_exception_handler)
    # ... 其余不变
```

## 验证方法
```bash
# 测试不存在的路由返回统一格式
curl -s http://localhost:8000/api/v1/nonexistent
# 预期: {"error":{"code":"HTTP_ERROR","message":"Not Found"}}
```
