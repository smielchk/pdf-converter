# BUG-001: 转换引擎初始化参数不匹配

## 摘要
调用 `EngineRegistry.get_engine()` 时传入了 `settings` 关键字参数，但 `BaseConvertEngine.__init__()` 及其子类的构造函数均不接受此参数，导致所有 PDF 转换请求失败。

## 严重级别
CRITICAL

## 影响
所有 PDF 转换请求（DOCX 和 PPTX）均返回 `failed` 状态，核心功能完全不可用。

## 根因
`backend/app/services/task_service.py:131-136` 中：
```python
convert_engine = EngineRegistry.get_engine(
    task.target_format,
    input_path=input_path,
    output_path=output_path,
    settings=settings,  # ← Bug: BaseConvertEngine 不接受此参数
)
```

而 `backend/app/engines/base.py` 中：
```python
def __init__(self, input_path: Path, output_path: Path) -> None:
    self.input_path = input_path
    self.output_path = output_path
```

## 修复方案

### 方案 A: 移除 settings 参数（推荐）
如果子类不需要 settings，直接移除：
```python
convert_engine = EngineRegistry.get_engine(
    task.target_format,
    input_path=input_path,
    output_path=output_path,
)
```

### 方案 B: 在基类中添加 settings 参数
如果某些子类需要 settings（如 pptx_image_dpi）：
```python
# base.py
def __init__(self, input_path: Path, output_path: Path, settings: Settings = None) -> None:
    self.input_path = input_path
    self.output_path = output_path
    self.settings = settings
```

## 修复后验证
1. 运行 Coder 测试: `pytest tests/ -v`
2. 运行 QA E2E: `node tests/e2e/test_qa_e2e.mjs`
3. 验证转换任务状态从 `pending` → `processing` → `completed`

## 文件
- `backend/app/services/task_service.py:135`
- `backend/app/engines/base.py`
- `backend/app/engines/pdf_to_docx.py`
- `backend/app/engines/pdf_to_pptx.py`
