# BUG-001: EngineRegistry kwargs 透传 TypeError

## 问题描述
`EngineRegistry.get_engine()` 通过 `**kwargs` 透传 `settings=settings` 给引擎类，
但 `PdfToDocxEngine` 继承 `BaseConvertEngine` 且未覆盖 `__init__`，
导致运行时 `TypeError: BaseConvertEngine.__init__() got an unexpected keyword argument 'settings'`。
**所有 PDF 转换任务失败**。

## 严重级别
CRITICAL

## 定位
- `engines/registry.py:46` — `return engine_cls(input_path=..., output_path=..., **kwargs)`
- `engines/base.py:27` — `def __init__(self, input_path: Path, output_path: Path)`
- `engines/pdf_to_docx.py` — 缺失 `__init__` 方法

## Root Cause
1. `task_service.py:140` 调用 `EngineRegistry.get_engine(fmt, ..., settings=settings)`
2. `get_engine` 的 `**kwargs` 将 `settings` 传给所有引擎类
3. `PdfToDocxEngine` 未覆盖 `__init__`，`BaseConvertEngine.__init__` 只接受 `input_path` 和 `output_path`
4. `PdfToPptxEngine` 有自定义 `__init__` 接受 `settings`，因此 PPTX 不受影响

## 修复建议

### 方案 A（推荐）：PdfToDocxEngine 添加 __init__
```python
# engines/pdf_to_docx.py
class PdfToDocxEngine(BaseConvertEngine):
    def __init__(
        self,
        input_path: Path,
        output_path: Path,
        settings: Settings | None = None,
        **kwargs,
    ) -> None:
        super().__init__(input_path, output_path)
        self.settings = settings or Settings()
```

### 方案 B：BaseConvertEngine 添加 **kwargs
```python
# engines/base.py
def __init__(self, input_path: Path, output_path: Path, **kwargs) -> None:
    self.input_path = input_path
    self.output_path = output_path
    # 子类可在 kwargs 中接收额外参数
```

## 验证方法
修复后运行:
```bash
# 1. Coder 测试
pytest tests/ -v
# 2. QA API 测试
QA_BASE_URL=http://127.0.0.1:8000 node test_qa_api.mjs
# 3. 手动验证
curl -X POST http://localhost:8000/api/v1/convert -F "file=@test.pdf" -F "target_format=docx"
```

## 注意
Coder 测试（91 passed）未暴露此 BUG，因为测试中直接实例化 Engine 而不经过 Registry。
建议补充集成测试覆盖 `EngineRegistry.get_engine()` 路径。
