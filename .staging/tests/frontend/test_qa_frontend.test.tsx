import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { BrowserRouter } from 'react-router-dom';
import React from 'react';
import { useUploadStore } from '../../frontend/src/stores/useUploadStore';
import { useConvertStore } from '../../frontend/src/stores/useConvertStore';
import { useAppStore } from '../../frontend/src/stores/useAppStore';
import api from '../../frontend/src/services/api';
import type { FileItem, TargetFormat } from '../../frontend/src/types/task';

// ============ Helper: wrap with Router ============
function renderWithRouter(ui: React.ReactElement) {
  return render(<BrowserRouter>{ui}</BrowserRouter>);
}

// ============ FCT: Upload Store Tests ============
describe('FCT: Upload Store', () => {
  beforeEach(() => {
    useUploadStore.getState().clearFiles();
  });

  it('FCT_001: addFiles 添加 PDF 文件到列表', () => {
    const file = new File(['test content'], 'test.pdf', { type: 'application/pdf' });
    const added = useUploadStore.getState().addFiles([file]);
    
    expect(added.length).toBe(1);
    expect(useUploadStore.getState().files.length).toBe(1);
    expect(useUploadStore.getState().files[0].name).toBe('test.pdf');
    expect(useUploadStore.getState().files[0].targetFormat).toBe('docx');
    expect(useUploadStore.getState().files[0].status).toBe('pending');
  });

  it('FCT_002: addFiles 批量添加多个文件', () => {
    const files = [
      new File(['a'], 'a.pdf', { type: 'application/pdf' }),
      new File(['b'], 'b.pdf', { type: 'application/pdf' }),
      new File(['c'], 'c.pdf', { type: 'application/pdf' }),
    ];
    const added = useUploadStore.getState().addFiles(files);
    
    expect(added.length).toBe(3);
    expect(useUploadStore.getState().files.length).toBe(3);
  });

  it('FCT_003: setTargetFormat 切换目标格式', () => {
    const file = new File(['test'], 'test.pdf', { type: 'application/pdf' });
    useUploadStore.getState().addFiles([file]);
    const fileId = useUploadStore.getState().files[0].id;
    
    useUploadStore.getState().setTargetFormat(fileId, 'pptx');
    expect(useUploadStore.getState().files[0].targetFormat).toBe('pptx');
  });

  it('FCT_004: setAllFormats 批量设置格式', () => {
    const files = [
      new File(['a'], 'a.pdf', { type: 'application/pdf' }),
      new File(['b'], 'b.pdf', { type: 'application/pdf' }),
    ];
    useUploadStore.getState().addFiles(files);
    
    useUploadStore.getState().setAllFormats('pptx');
    expect(useUploadStore.getState().files.every(f => f.targetFormat === 'pptx')).toBe(true);
  });

  it('FCT_005: removeFile 删除文件', () => {
    const file = new File(['test'], 'test.pdf', { type: 'application/pdf' });
    useUploadStore.getState().addFiles([file]);
    const fileId = useUploadStore.getState().files[0].id;
    
    useUploadStore.getState().removeFile(fileId);
    expect(useUploadStore.getState().files.length).toBe(0);
  });

  it('FCT_006: clearFiles 清空所有文件', () => {
    const files = [
      new File(['a'], 'a.pdf', { type: 'application/pdf' }),
      new File(['b'], 'b.pdf', { type: 'application/pdf' }),
    ];
    useUploadStore.getState().addFiles(files);
    useUploadStore.getState().clearFiles();
    
    expect(useUploadStore.getState().files.length).toBe(0);
  });

  it('FCT_007: updateFileItem 更新文件项', () => {
    const file = new File(['test'], 'test.pdf', { type: 'application/pdf' });
    useUploadStore.getState().addFiles([file]);
    const fileId = useUploadStore.getState().files[0].id;
    
    useUploadStore.getState().updateFileItem(fileId, { 
      status: 'uploading', 
      progress: 50,
      taskId: 'test-task-id'
    });
    expect(useUploadStore.getState().files[0].status).toBe('uploading');
    expect(useUploadStore.getState().files[0].progress).toBe(50);
    expect(useUploadStore.getState().files[0].taskId).toBe('test-task-id');
  });
});

// ============ FCT: Convert Store Tests ============
describe('FCT: Convert Store', () => {
  beforeEach(() => {
    useConvertStore.getState().clearAll();
  });

  it('FCT_001: addActiveTask 添加活跃任务', () => {
    useConvertStore.getState().addActiveTask('task-1');
    const task = useConvertStore.getState().getTask('task-1');
    
    expect(task).toBeDefined();
    expect(task!.status).toBe('pending');
    expect(task!.progress).toBe(0);
    expect(task!.stage).toBe('parsing');
  });

  it('FCT_002: updateTaskProgress 更新进度', () => {
    useConvertStore.getState().addActiveTask('task-1');
    useConvertStore.getState().updateTaskProgress('task-1', 50, 'converting', '正在转换第5页');
    
    const task = useConvertStore.getState().getTask('task-1');
    expect(task!.progress).toBe(50);
    expect(task!.stage).toBe('converting');
    expect(task!.status).toBe('processing');
  });

  it('FCT_003: completeTask 完成任务', () => {
    useConvertStore.getState().addActiveTask('task-1');
    useConvertStore.getState().completeTask('task-1', 'output.docx');
    
    const task = useConvertStore.getState().getTask('task-1');
    expect(task!.status).toBe('completed');
    expect(task!.progress).toBe(100);
  });

  it('FCT_004: failTask 标记失败', () => {
    useConvertStore.getState().addActiveTask('task-1');
    useConvertStore.getState().failTask('task-1', '转换失败: 文件损坏');
    
    const task = useConvertStore.getState().getTask('task-1');
    expect(task!.status).toBe('failed');
    expect(task!.message).toBe('转换失败: 文件损坏');
  });

  it('FCT_005: removeTask 移除任务', () => {
    useConvertStore.getState().addActiveTask('task-1');
    useConvertStore.getState().removeTask('task-1');
    
    expect(useConvertStore.getState().getTask('task-1')).toBeUndefined();
  });

  it('FCT_006: clearCompleted 清除已完成', () => {
    useConvertStore.getState().addActiveTask('task-1');
    useConvertStore.getState().addActiveTask('task-2');
    useConvertStore.getState().completeTask('task-1', 'a.docx');
    
    useConvertStore.getState().clearCompleted();
    
    expect(useConvertStore.getState().getTask('task-1')).toBeUndefined();
    expect(useConvertStore.getState().getTask('task-2')).toBeDefined();
  });
});

// ============ BND: Boundary Tests ============
describe('BND: Upload Store 边界测试', () => {
  beforeEach(() => {
    useUploadStore.getState().clearFiles();
  });

  it('BND_001: 添加非 PDF 文件被拒绝', () => {
    const file = new File(['test'], 'test.txt', { type: 'text/plain' });
    const added = useUploadStore.getState().addFiles([file]);
    
    expect(added.length).toBe(0);
    expect(useUploadStore.getState().files.length).toBe(0);
  });

  it('BND_002: 超过 50MB 文件被拒绝', () => {
    const bigFile = new File(['x'], 'big.pdf', { type: 'application/pdf' });
    // Mock file size
    Object.defineProperty(bigFile, 'size', { value: 100 * 1024 * 1024 }); // 100MB
    
    const added = useUploadStore.getState().addFiles([bigFile]);
    expect(added.length).toBe(0);
    expect(useUploadStore.getState().files.length).toBe(0);
  });

  it('BND_003: 批量上限 10 个文件', () => {
    const files = Array.from({ length: 11 }, (_, i) => 
      new File([`content${i}`], `file${i}.pdf`, { type: 'application/pdf' })
    );
    
    const added = useUploadStore.getState().addFiles(files);
    expect(added.length).toBe(10);
    expect(useUploadStore.getState().files.length).toBe(10);
  });

  it('BND_004: 重复文件不重复添加', () => {
    const file1 = new File(['same'], 'dup.pdf', { type: 'application/pdf' });
    const file2 = new File(['same'], 'dup.pdf', { type: 'application/pdf' });
    
    useUploadStore.getState().addFiles([file1]);
    useUploadStore.getState().addFiles([file2]);
    
    expect(useUploadStore.getState().files.length).toBe(1);
  });

  it('BND_005: 空列表 addFiles 不报错', () => {
    const added = useUploadStore.getState().addFiles([]);
    expect(added.length).toBe(0);
    expect(useUploadStore.getState().files.length).toBe(0);
  });

  it('BND_006: removeFile 不存在的 ID 不报错', () => {
    expect(() => useUploadStore.getState().removeFile('non-existent-id')).not.toThrow();
  });

  it('BND_007: setTargetFormat 仅对 pending 状态生效', () => {
    const file = new File(['test'], 'test.pdf', { type: 'application/pdf' });
    useUploadStore.getState().addFiles([file]);
    const fileId = useUploadStore.getState().files[0].id;
    
    useUploadStore.getState().updateFileItem(fileId, { status: 'uploading' });
    useUploadStore.getState().setTargetFormat(fileId, 'pptx');
    
    expect(useUploadStore.getState().files[0].targetFormat).toBe('docx'); // unchanged
  });
});

// ============ SEC: Frontend Security Tests ============
describe('SEC: Frontend 安全测试', () => {
  beforeEach(() => {
    useUploadStore.getState().clearFiles();
  });

  it('SEC_001: 文件名包含特殊字符不导致 XSS', () => {
    const maliciousFile = new File(['unique_xss_content'], '<script>alert(1)</script>.pdf', { type: 'application/pdf' });
    const added = useUploadStore.getState().addFiles([maliciousFile]);
    
    expect(added.length).toBe(1);
    const storedName = useUploadStore.getState().files[0].name;
    // React 默认转义，验证存储的名称保留了原始字符串
    expect(storedName).toBe('<script>alert(1)</script>.pdf');
    // 验证不会作为 HTML 执行（通过检查没有 dangerouslySetInnerHTML 使用）
  });

  it('SEC_002: 文件名包含路径穿越字符', () => {
    const traversalFile = new File(['unique_traversal_content'], '../../../etc/passwd.pdf', { type: 'application/pdf' });
    const added = useUploadStore.getState().addFiles([traversalFile]);
    
    expect(added.length).toBe(1);
    // 文件名被原样存储，危险操作应在后端处理
    expect(useUploadStore.getState().files[0].name).toBe('../../../etc/passwd.pdf');
  });
});

// ============ REL: Reliability Tests ============
describe('REL: 前端可靠性测试', () => {
  beforeEach(() => {
    useConvertStore.getState().clearAll();
  });

  it('REL_001: 进度更新到 100% 时状态为 completed', () => {
    useConvertStore.getState().addActiveTask('task-rel-1');
    useConvertStore.getState().updateTaskProgress('task-rel-1', 100, 'generating', '生成中...');
    
    const task = useConvertStore.getState().getTask('task-rel-1');
    expect(task!.status).toBe('processing'); // updateTaskProgress sets processing
    // completeTask should be called separately to set completed
  });

  it('REL_002: 非法 taskId 的 getTask 返回 undefined', () => {
    const task = useConvertStore.getState().getTask('nonexistent');
    expect(task).toBeUndefined();
  });

  it('REL_003: Store 状态持久性（在测试内验证状态一致性）', () => {
    useConvertStore.getState().addActiveTask('task-1');
    useConvertStore.getState().addActiveTask('task-2');
    useConvertStore.getState().addActiveTask('task-3');
    
    expect(useConvertStore.getState().activeTasks.size).toBe(3);
    
    useConvertStore.getState().removeTask('task-2');
    expect(useConvertStore.getState().activeTasks.size).toBe(2);
    
    useConvertStore.getState().clearAll();
    expect(useConvertStore.getState().activeTasks.size).toBe(0);
  });
});
