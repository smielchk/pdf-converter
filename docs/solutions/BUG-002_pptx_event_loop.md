# BUG-002: PPTX 线程池事件循环错误 — PPTX 核心功能不可用

## 缺陷信息
- **ID**: BUG-002
- **严重级别**: CRITICAL
- **发现日期**: 2026-04-17
- **QA Agent**: v2.2.0
- **关联需求**: REQ_CONVERT_002 (PDF → PPTX 转换)

## 根因分析

`task_service.py` 中的 `progress_callback` 闭包在 `asyncio.to_thread()` 创建的线程池中执行。
回调内使用 `asyncio.get_event_loop()` 获取事件循环引用，然后调用 `call_soon_threadsafe()`。

在 Python 3.10+，`asyncio.get_event_loop()` 在没有运行事件循环的线程中抛出 `RuntimeError`。
`asyncio.to_thread()` 创建的线程池线程（`ThreadPoolExecutor`）没有运行的事件循环。

**调用链**:
```
async run_conversion()
  → await engine.convert(progress_callback=progress_callback)
    → await asyncio.to_thread(_do_convert)
      → _do_convert() 在 ThreadPoolExecutor 线程中执行
        → progress_callback(50, "converting", ...)
          → asyncio.get_event_loop()  ← RuntimeError! 线程中无事件循环
            → call_soon_threadsafe() 永远不会执行
```

**代码定位**:
- `app/services/task_service.py:128` — `asyncio.get_event_loop().call_soon_threadsafe(...)`
- `app/services/task_service.py:184` — `loop = asyncio.get_event_loop()` (在 `_safe_ws_progress` 中)

## 影响范围
- PPTX 转换任务 100% 失败
- WebSocket 进度推送不工作
- DOCX 转换虽然不使用 `asyncio.to_thread` (pdf2docx 是同步库)，但 progress_callback 也在线程中执行，因此 DOCX 转换的进度推送同样受影响（虽然 BUG-001 先阻断了 DOCX 转换本身）

## 修复方案

### 方案 (推荐): 在 async 上下文中捕获事件循环引用

```python
# app/services/task_service.py — run_conversion() 方法
async def run_conversion(self, task_id: str) -> None:
    # ... existing setup code ...
    
    # 在 async 上下文中捕获主事件循环引用
    main_loop = asyncio.get_running_loop()
    
    def progress_callback(current: int, stage: str, message: str) -> None:
        task.progress = min(current, 100)
        task.error_message = None
        db.commit()
        # 使用捕获的 main_loop 引用，不依赖线程中的事件循环
        main_loop.call_soon_threadsafe(
            _safe_ws_progress, self.ws_manager, task_id, current, stage, message
        )
    
    # ... rest of conversion logic ...


def _safe_ws_progress(manager, task_id, progress, stage, message):
    """Fire-and-forget WS progress push (called from a sync thread)."""
    try:
        # 此处不需要 get_event_loop()，因为 call_soon_threadsafe 已经确保
        # 回调在主线程的事件循环中执行
        loop = asyncio.get_event_loop()
        loop.create_task(manager.send_progress(task_id, progress, stage, message))
    except RuntimeError:
        pass  # no running loop (should not happen after fix)
```

### 关键变更说明

1. `asyncio.get_running_loop()` 只能在 async 上下文中调用，返回当前运行的事件循环
2. `main_loop` 变量在闭包中被 progress_callback 捕获，线程安全地传递到线程池
3. `main_loop.call_soon_threadsafe()` 是线程安全的，可以从任何线程调用
4. `_safe_ws_progress` 在主线程事件循环中执行，此时 `get_event_loop()` 可以正常工作

## 验证方法
```bash
# 1. 修复后运行 Coder 测试
cd backend && python -m pytest tests/test_engines.py -v

# 2. 运行 QA 测试
cd backend && python -m pytest tests/qa_tests/test_qa_functional.py::TestQaFctPptxSlideCount -v

# 3. 运行时验证 — 启动服务并测试 PPTX 转换
uvicorn app.main:app --port 8000
curl -X POST http://localhost:8000/api/v1/convert \
  -F "file=@test.pdf" -F "target_format=pptx"
# 等待 → GET /api/v1/tasks/{id} → 应 status=completed

# 4. WebSocket 进度推送验证
# 连接 ws://localhost:8000/ws/progress/{task_id}，应收到 progress 事件
```

## 经验教训

1. **Python 3.10+ 的 `asyncio.get_event_loop()` 行为变更**是常见的兼容性陷阱。在 3.9 中它会隐式创建新循环，在 3.10+ 中只返回当前线程的运行循环。
2. **线程池 + async 的正确模式**: 在 async 上下文中提前捕获 `asyncio.get_running_loop()`，然后通过闭包传递给线程池函数。`call_soon_threadsafe()` 是线程安全的桥梁。
3. **`asyncio.to_thread()` 的文档提醒**: "Functions called via to_thread should not call asyncio functions directly" — 应该使用回调/队列模式与事件循环通信。
