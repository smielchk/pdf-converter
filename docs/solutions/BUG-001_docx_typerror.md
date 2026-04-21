# BUG-001: DOCX 转换 TypeError — DOCX 核心功能完全不可用

## 缺陷信息
- **ID**: BUG-001
- **严重级别**: CRITICAL
- **发现日期**: 2026-04-17
- **QA Agent**: v2.2.0
- **关联需求**: REQ_CONVERT_001 (PDF → DOCX 转换)

## 根因分析

`task_service.py:140` 调用 `EngineRegistry.get_engine()` 时传递了 `settings=settings` 参数。
`EngineRegistry.get_engine()` 使用 `**kwargs` 将所有参数透传给引擎构造函数。
`PdfToDocxEngine.__init__()` 只接受 `input_path` 和 `output_path` 两个参数，不接受 `settings`。
`PdfToPptxEngine.__init__()` 额外接受了 `settings` 和 `mode` 参数。

**调用链**:
```
task_service.run_conversion()
  → EngineRegistry.get_engine("docx", input_path=..., output_path=..., settings=settings)
    → PdfToDocxEngine(input_path=..., output_path=..., settings=...)  ← TypeError!
```

**代码定位**:
- `app/services/task_service.py:140`
- `app/engines/registry.py:39`
- `app/engines/pdf_to_docx.py:17`

## 影响范围
- 所有 DOCX 转换请求 100% 失败
- 任务状态: pending → failed (跳过 processing)
- 错误信息泄漏内部实现细节: `BaseConvertEngine.__init__() got an unexpected keyword argument 'settings'`

## 修复方案

### 方案 A (推荐): PdfToDocxEngine 添加 **kwargs

最小改动，保持 EngineRegistry 透传设计不变。

```python
# app/engines/pdf_to_docx.py
class PdfToDocxEngine(BaseConvertEngine):
    def __init__(self, input_path: Path, output_path: Path, **kwargs) -> None:
        super().__init__(input_path, output_path)
        # 忽略不需要的 kwargs（如 settings）
```

### 方案 B: EngineRegistry 过滤 kwargs

在 get_engine() 中使用 inspect 过滤有效参数。

```python
# app/engines/registry.py
import inspect

@classmethod
def get_engine(cls, fmt, input_path, output_path, **kwargs):
    engine_cls = cls._engines.get(fmt)
    if engine_cls is None:
        raise ValueError(f"No engine registered for format: {fmt}")
    
    # 只传递引擎构造函数实际接受的参数
    sig = inspect.signature(engine_cls.__init__)
    valid_kwargs = {
        k: v for k, v in kwargs.items()
        if k in sig.parameters
    }
    return engine_cls(input_path=input_path, output_path=output_path, **valid_kwargs)
```

### 方案 C: task_service 按格式传递参数

```python
# app/services/task_service.py
engine_kwargs = {}
if task.target_format == "pptx":
    engine_kwargs["settings"] = settings

convert_engine = EngineRegistry.get_engine(
    task.target_format,
    input_path=input_path,
    output_path=output_path,
    **engine_kwargs,
)
```

## 验证方法
```bash
# 1. 修复后运行 Coder 测试
cd backend && python -m pytest tests/test_engines.py -v

# 2. 运行 QA 测试
cd backend && python -m pytest tests/qa_tests/test_qa_functional.py -v

# 3. 运行时验证
uvicorn app.main:app --port 8000
curl -X POST http://localhost:8000/api/v1/convert \
  -F "file=@test.pdf" -F "target_format=docx"
# 等待 → GET /api/v1/tasks/{id} → 应 status=completed
```

## 经验教训
EngineRegistry 的 `**kwargs` 透传设计看似灵活，但缺乏类型安全。当不同引擎的构造函数签名不一致时，运行时才发现参数错误。建议：
1. 使用 `inspect.signature()` 做参数过滤（方案 B）
2. 或者在引擎注册时声明接受的参数列表
3. 编写集成测试覆盖 EngineRegistry → 各引擎的实例化路径
