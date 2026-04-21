# BUG-003: original_filename 路径穿越字符未过滤

## 缺陷信息
- **ID**: BUG-003
- **严重级别**: MAJOR
- **发现日期**: 2026-04-17
- **QA Agent**: v2.2.0
- **关联需求**: REQ_CONVERT_016 (路径穿越防护)

## 根因分析

`file_service.py` 中的 `secure_filename()` 函数正确处理了**存储路径**（使用 `Path(filename).name` 提取文件名，替换特殊字符），确保文件系统层面安全。

但 `convert.py:64` 将**原始的** `file.filename`（未经 `secure_filename()` 处理）存入数据库的 `original_filename` 字段。API 返回给前端的 `original_filename` 包含未过滤的路径穿越字符（如 `../../../etc/passwd.pdf`）。

**存储安全但 API 泄漏**:
- 磁盘路径: `data/uploads/{task_id}/passwd.pdf` ✅ 安全
- DB original_filename: `../../../etc/passwd.pdf` ❌ 未过滤
- API 响应: `"original_filename": "../../../etc/passwd.pdf"` ❌ 泄漏

## 影响范围
- API 返回的文件名可能被前端直接用于下载文件名（Content-Disposition header）
- 如果前端或其他下游服务使用 `original_filename` 构造文件路径，可能导致路径穿越
- 日志中记录未过滤的文件名

## 修复方案

### 方案 (推荐): 在存入 DB 前使用 secure_filename 处理

```python
# app/api/v1/convert.py — convert_file() 和 convert_batch() 函数
from app.services.file_service import secure_filename

# 在 convert_file() 中:
task = task_service.create_task(
    id=task_id,
    original_filename=secure_filename(file.filename or "upload.pdf"),  # ← 使用安全化后的名称
    original_file_path=meta["path"],
    target_format=target_format,
    file_size=meta["size"],
    page_count=meta["page_count"],
)

# 在 convert_batch() 中:
task = task_service.create_task(
    id=task_id,
    original_filename=secure_filename(f.filename or "upload.pdf"),  # ← 同样处理
    ...
)
```

### 注意事项

`secure_filename()` 会截断文件名到 200 字符并替换特殊字符。这可能导致文件名看起来不太"自然"（如 `my_report_v2.3_final.pdf` 保持不变，但 `../../../etc/passwd.pdf` 变为 `passwd.pdf`）。对于用户可见的文件名，这是正确行为。

## 验证方法
```bash
# 修复后运行 QA 测试
cd backend && python -m pytest tests/qa_tests/test_qa_boundary_security.py::TestQaSecPathTraversal -v

# 运行时验证
curl -X POST http://localhost:8000/api/v1/convert \
  -F "file=@test.pdf;filename=../../../etc/passwd.pdf" -F "target_format=docx"
# API 响应中 original_filename 应为 "passwd.pdf" 而非 "../../../etc/passwd.pdf"
```

## 经验教训

安全防护需要**全链路覆盖**。仅对存储路径做 sanitize 是不够的，还需要对 API 返回数据、日志输出等所有出口做处理。建议在代码审查时检查所有用户输入的"入口"和"出口"。
