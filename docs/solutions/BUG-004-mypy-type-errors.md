# BUG-004: mypy 类型错误 26 个

## 问题描述
mypy 静态类型检查发现 26 个类型错误，主要集中在:
1. `Column[str]` 与 `str` 类型不匹配 (SQLAlchemy ORM 返回 Column 类型)
2. `db.get()` 可能返回 None 但未做空值检查

## 严重级别
HIGH

## 定位
- `services/task_service.py` — 16 个错误
- `api/v1/convert.py` — 7 个错误
- `api/v1/download.py` — 3 个错误

## Root Cause
SQLAlchemy 2.0 的 Column 泛型在 ORM 属性访问时返回 `Column[T]` 而非 `T`，
直接传递给期望 `str` 的函数会导致类型不匹配。

## 修复建议
1. 使用 `str(task.original_filename)` 显式转换
2. 对 `db.get()` 返回值做 None check:
```python
task = db.get(ConversionTask, task_id)
if task is None:
    raise TaskNotFoundError()
```
3. 对 `save_upload` 返回值添加类型标注:
```python
def save_upload(...) -> dict[str, str | int]:
```

## 验证方法
```bash
mypy app/ --ignore-missing-imports
# 预期: 0 errors
```
