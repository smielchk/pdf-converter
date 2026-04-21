# BUG-003: mypy 类型错误

## 摘要
mypy 在 `task_service.py`、`download.py`、`convert.py` 中发现 13+ 处类型不兼容错误，主要是 SQLAlchemy Column 类型与 Python 基础类型的赋值不匹配。

## 严重级别
HIGH (质量)

## 影响
类型安全隐患，可能在运行时产生意外行为。

## 根因
SQLAlchemy ORM 模型的列类型注解未正确使用 `Mapped[]` 泛型，导致 mypy 将 `Column[str]` 视为与 `str` 不兼容。

## 修复方案
使用 SQLAlchemy 2.0 的 `Mapped[]` 类型注解：

```python
# 修改前
status: str = Column(String, default="pending")
progress: int = Column(Integer, default=0)

# 修改后
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column

status: Mapped[str] = mapped_column(String, default="pending")
progress: Mapped[int] = mapped_column(Integer, default=0)
```

## 文件
- `backend/app/models/task.py` (模型定义)
- `backend/app/services/task_service.py:151-180`
- `backend/app/api/v1/download.py:59,101,102`
- `backend/app/api/v1/convert.py:73,75`
