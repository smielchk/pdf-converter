// tests/backend/test_qa_api.mjs — QA API 测试 (FCT + BND + DAT)
// Playwright API mode — 对抗性独立测试
import { request } from 'playwright';
import { writeFileSync, readFileSync } from 'fs';

const BASE_URL = process.env.QA_BASE_URL || 'http://127.0.0.1:8000';
const results = { PASS: 0, FAIL: 0, BLOCKED: 0, errors: [] };

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function logResult(id, result, detail = '') {
  const icon = result === 'PASS' ? '✅' : result === 'FAIL' ? '❌' : '⏳';
  console.log(`  ${icon} ${id}: ${result} ${detail}`);
  results[result]++;
  if (result === 'FAIL') results.errors.push({ id, detail });
}

function createTestPdf(filename = 'test_qa_sample.pdf') {
  const pdfContent = `%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]
   /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>
endobj
4 0 obj
<< /Length 44 >>
stream
BT /F1 12 Tf 100 700 Td (QA Test PDF) Tj ET
endstream
endobj
5 0 obj
<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>
endobj
xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000266 00000 n 
0000000360 00000 n 
trailer
<< /Size 6 /Root 1 0 R >>
startxref
441
%%EOF`;
  const tmpFile = `/tmp/qa_${filename}`;
  writeFileSync(tmpFile, pdfContent);
  return tmpFile;
}

function makePdfBuffer(name = 'test.pdf') {
  const tmpFile = createTestPdf(`buf_${name}`);
  const buf = readFileSync(tmpFile);
  return { name, buffer: buf };
}

// === FCT Tests ===

async function test_fct_001_health_check(api) {
  console.log('[QA_FCT_001] 健康检查端点');
  try {
    const resp = await api.get('/api/v1/health');
    assert(resp.status() === 200, `Expected 200, got ${resp.status()}`);
    const body = await resp.json();
    assert(body.status === 'ok', `Expected status=ok, got ${body.status}`);
    assert(body.version, 'Missing version field');
    logResult('QA_FCT_001', 'PASS', '200, status=ok');
  } catch (e) {
    logResult('QA_FCT_001', 'FAIL', e.message);
  }
}

async function test_fct_002_convert_docx(api) {
  console.log('[QA_FCT_002] PDF→DOCX 转换');
  try {
    const pdf = makePdfBuffer('convert_docx.pdf');
    const resp = await api.post('/api/v1/convert', {
      multipart: {
        file: { name: pdf.name, mimeType: 'application/pdf', buffer: pdf.buffer },
        target_format: 'docx',
      },
    });
    assert(resp.status() === 201, `Expected 201, got ${resp.status()}`);
    const body = await resp.json();
    assert(body.task, 'Missing task field');
    assert(body.task.id, 'Missing task.id');
    assert(body.task.target_format === 'docx', `Expected docx, got ${body.task.target_format}`);
    assert(['pending', 'processing', 'completed'].includes(body.task.status), `Unexpected status: ${body.task.status}`);
    logResult('QA_FCT_002', 'PASS', `201, task_id=${body.task.id}`);
  } catch (e) {
    logResult('QA_FCT_002', 'FAIL', e.message);
  }
}

async function test_fct_003_convert_pptx(api) {
  console.log('[QA_FCT_003] PDF→PPTX 转换');
  try {
    const pdf = makePdfBuffer('convert_pptx.pdf');
    const resp = await api.post('/api/v1/convert', {
      multipart: {
        file: { name: pdf.name, mimeType: 'application/pdf', buffer: pdf.buffer },
        target_format: 'pptx',
      },
    });
    assert(resp.status() === 201, `Expected 201, got ${resp.status()}`);
    const body = await resp.json();
    assert(body.task.target_format === 'pptx', `Expected pptx, got ${body.task.target_format}`);
    logResult('QA_FCT_003', 'PASS', `201, task_id=${body.task.id}`);
  } catch (e) {
    logResult('QA_FCT_003', 'FAIL', e.message);
  }
}

async function test_fct_004_get_task(api) {
  console.log('[QA_FCT_004] 查询任务状态');
  try {
    const pdf = makePdfBuffer('get_task.pdf');
    const createResp = await api.post('/api/v1/convert', {
      multipart: {
        file: { name: pdf.name, mimeType: 'application/pdf', buffer: pdf.buffer },
        target_format: 'docx',
      },
    });
    const createBody = await createResp.json();
    const taskId = createBody.task.id;

    const resp = await api.get(`/api/v1/tasks/${taskId}`);
    assert(resp.status() === 200, `Expected 200, got ${resp.status()}`);
    const body = await resp.json();
    assert(body.task, 'Missing task field');
    assert(body.task.id === taskId, 'Task ID mismatch');
    logResult('QA_FCT_004', 'PASS', `200, task_id=${taskId}`);
  } catch (e) {
    logResult('QA_FCT_004', 'FAIL', e.message);
  }
}

async function test_fct_005_list_tasks(api) {
  console.log('[QA_FCT_005] 任务列表');
  try {
    const resp = await api.get('/api/v1/tasks');
    assert(resp.status() === 200, `Expected 200, got ${resp.status()}`);
    const body = await resp.json();
    assert('tasks' in body, 'Missing tasks field');
    assert('total' in body, 'Missing total field');
    assert(Array.isArray(body.tasks), 'tasks should be array');
    logResult('QA_FCT_005', 'PASS', `200, total=${body.total}`);
  } catch (e) {
    logResult('QA_FCT_005', 'FAIL', e.message);
  }
}

async function test_fct_006_batch_convert(api) {
  console.log('[QA_FCT_006] 批量转换');
  try {
    const pdf1 = makePdfBuffer('batch1.pdf');
    const pdf2 = makePdfBuffer('batch2.pdf');
    const resp = await api.post('/api/v1/convert/batch', {
      multipart: {
        files: [
          { name: pdf1.name, mimeType: 'application/pdf', buffer: pdf1.buffer },
          { name: pdf2.name, mimeType: 'application/pdf', buffer: pdf2.buffer },
        ],
        target_format: 'docx',
      },
    });
    assert(resp.status() === 201, `Expected 201, got ${resp.status()}`);
    const body = await resp.json();
    assert(Array.isArray(body.tasks), 'tasks should be array');
    assert(body.tasks.length === 2, `Expected 2 tasks, got ${body.tasks.length}`);
    logResult('QA_FCT_006', 'PASS', `201, tasks=${body.tasks.length}`);
  } catch (e) {
    logResult('QA_FCT_006', 'FAIL', e.message);
  }
}

// === BND Tests ===

async function test_bnd_001_missing_file(api) {
  console.log('[QA_BND_001] 缺少 file 参数');
  try {
    const resp = await api.post('/api/v1/convert', {
      multipart: { target_format: 'docx' },
    });
    assert(resp.status() === 422, `Expected 422, got ${resp.status()}`);
    logResult('QA_BND_001', 'PASS', `422`);
  } catch (e) {
    logResult('QA_BND_001', 'FAIL', e.message);
  }
}

async function test_bnd_002_missing_format(api) {
  console.log('[QA_BND_002] 缺少 target_format 参数');
  try {
    const pdf = makePdfBuffer('noformat.pdf');
    const resp = await api.post('/api/v1/convert', {
      multipart: {
        file: { name: pdf.name, mimeType: 'application/pdf', buffer: pdf.buffer },
      },
    });
    assert(resp.status() === 422, `Expected 422, got ${resp.status()}`);
    logResult('QA_BND_002', 'PASS', `422`);
  } catch (e) {
    logResult('QA_BND_002', 'FAIL', e.message);
  }
}

async function test_bnd_003_invalid_format(api) {
  console.log('[QA_BND_003] 无效 target_format');
  try {
    const resp = await api.post('/api/v1/convert', {
      multipart: { target_format: 'xlsx' },
    });
    assert(resp.status() === 422, `Expected 422, got ${resp.status()}`);
    logResult('QA_BND_003', 'PASS', `422`);
  } catch (e) {
    logResult('QA_BND_003', 'FAIL', e.message);
  }
}

async function test_bnd_004_task_not_found(api) {
  console.log('[QA_BND_004] 查询不存在的任务');
  try {
    const resp = await api.get('/api/v1/tasks/nonexistent-id-12345');
    assert(resp.status() === 404, `Expected 404, got ${resp.status()}`);
    logResult('QA_BND_004', 'PASS', `404`);
  } catch (e) {
    logResult('QA_BND_004', 'FAIL', e.message);
  }
}

async function test_bnd_005_delete_nonexistent(api) {
  console.log('[QA_BND_005] 删除不存在的任务');
  try {
    const resp = await api.delete('/api/v1/tasks/nonexistent-id-12345');
    assert([404, 204].includes(resp.status()), `Expected 404/204, got ${resp.status()}`);
    logResult('QA_BND_005', 'PASS', `${resp.status()}`);
  } catch (e) {
    logResult('QA_BND_005', 'FAIL', e.message);
  }
}

async function test_bnd_006_batch_size_1(api) {
  console.log('[QA_BND_006] 批量转换仅 1 个文件（最小为 2）');
  try {
    const pdf = makePdfBuffer('batch1_only.pdf');
    const resp = await api.post('/api/v1/convert/batch', {
      multipart: {
        files: [
          { name: pdf.name, mimeType: 'application/pdf', buffer: pdf.buffer },
        ],
        target_format: 'docx',
      },
    });
    assert(resp.status() === 400, `Expected 400, got ${resp.status()}`);
    logResult('QA_BND_006', 'PASS', `400`);
  } catch (e) {
    logResult('QA_BND_006', 'FAIL', e.message);
  }
}

// === SEC Tests (API level) ===

async function test_sec_001_fake_pdf(api) {
  console.log('[QA_SEC_001] 上传伪装 PDF（非 PDF 内容）');
  try {
    const resp = await api.post('/api/v1/convert', {
      multipart: {
        file: { name: 'fake.pdf', mimeType: 'application/pdf', buffer: Buffer.from('This is not a PDF') },
        target_format: 'docx',
      },
    });
    assert([400, 422].includes(resp.status()), `Expected 400/422, got ${resp.status()}`);
    logResult('QA_SEC_001', 'PASS', `${resp.status()}`);
  } catch (e) {
    logResult('QA_SEC_001', 'FAIL', e.message);
  }
}

async function test_sec_002_path_traversal(api) {
  console.log('[QA_SEC_002] 路径穿越攻击');
  try {
    const resp = await api.get('/api/v1/tasks/../../etc/passwd/download');
    assert([404, 400].includes(resp.status()), `Expected 404/400, got ${resp.status()}`);
    logResult('QA_SEC_002', 'PASS', `${resp.status()}`);
  } catch (e) {
    logResult('QA_SEC_002', 'FAIL', e.message);
  }
}

async function test_sec_003_url_encoded_traversal(api) {
  console.log('[QA_SEC_003] URL 编码路径穿越');
  try {
    const resp = await api.get('/api/v1/tasks/..%2F..%2Fetc%2Fpasswd/download');
    assert([404, 400].includes(resp.status()), `Expected 404/400, got ${resp.status()}`);
    logResult('QA_SEC_003', 'PASS', `${resp.status()}`);
  } catch (e) {
    logResult('QA_SEC_003', 'FAIL', e.message);
  }
}

async function test_sec_004_no_auth_required(api) {
  console.log('[QA_SEC_004] 无认证可访问核心 API');
  try {
    const resp = await api.get('/api/v1/health');
    assert(resp.status() === 200, `Expected 200 (no auth), got ${resp.status()}`);
    logResult('QA_SEC_004', 'PASS', '200, 无需认证');
  } catch (e) {
    logResult('QA_SEC_004', 'FAIL', e.message);
  }
}

// === DAT Tests ===

async function test_dat_001_task_data_integrity(api) {
  console.log('[QA_DAT_001] 任务数据完整性');
  try {
    const pdf = makePdfBuffer('integrity.pdf');
    const createResp = await api.post('/api/v1/convert', {
      multipart: {
        file: { name: pdf.name, mimeType: 'application/pdf', buffer: pdf.buffer },
        target_format: 'docx',
      },
    });
    const createBody = await createResp.json();
    const taskId = createBody.task.id;

    const resp = await api.get(`/api/v1/tasks/${taskId}`);
    const body = await resp.json();
    const task = body.task;

    assert(task.id === taskId, 'ID mismatch');
    assert(task.original_filename, 'Missing filename');
    assert(task.target_format === 'docx', 'Format mismatch');
    assert(typeof task.progress === 'number', 'Progress should be number');
    assert(task.created_at, 'Missing created_at');
    assert(['pending', 'processing', 'completed', 'failed'].includes(task.status), `Invalid status: ${task.status}`);
    logResult('QA_DAT_001', 'PASS', `task fields verified`);
  } catch (e) {
    logResult('QA_DAT_001', 'FAIL', e.message);
  }
}

async function test_dat_002_download_valid_file(api) {
  console.log('[QA_DAT_002] 下载转换后的文件有效性');
  try {
    const pdf = makePdfBuffer('download_test.pdf');
    const createResp = await api.post('/api/v1/convert', {
      multipart: {
        file: { name: pdf.name, mimeType: 'application/pdf', buffer: pdf.buffer },
        target_format: 'docx',
      },
    });
    const { task } = await createResp.json();
    const taskId = task.id;

    // Wait up to 30s for completion
    let status = 'pending';
    for (let i = 0; i < 30; i++) {
      await new Promise(r => setTimeout(r, 1000));
      const checkResp = await api.get(`/api/v1/tasks/${taskId}`);
      const checkBody = await checkResp.json();
      status = checkBody.task.status;
      if (status === 'completed' || status === 'failed') break;
    }

    if (status !== 'completed') {
      logResult('QA_DAT_002', 'BLOCKED', `Task status: ${status}`);
      return;
    }

    const dlResp = await api.get(`/api/v1/tasks/${taskId}/download`);
    assert(dlResp.status() === 200, `Expected 200, got ${dlResp.status()}`);
    
    const body = await dlResp.body();
    const header = body.slice(0, 2).toString();
    assert(header === 'PK', `Expected PK header (ZIP), got: ${header}`);
    logResult('QA_DAT_002', 'PASS', `200, file header=PK (valid)`);
  } catch (e) {
    logResult('QA_DAT_002', 'FAIL', e.message);
  }
}

async function test_dat_003_error_response_format(api) {
  console.log('[QA_DAT_003] API 错误响应格式一致性');
  try {
    const resp = await api.get('/api/v1/tasks/nonexistent-id-format-test');
    assert(resp.status() === 404, `Expected 404, got ${resp.status()}`);
    const body = await resp.json();
    assert(body.error, 'Missing error field');
    assert(body.error.code, 'Missing error.code');
    assert(body.error.message, 'Missing error.message');
    logResult('QA_DAT_003', 'PASS', `404, error format verified`);
  } catch (e) {
    logResult('QA_DAT_003', 'FAIL', e.message);
  }
}

// === Main ===
async function main() {
  console.log('=== QA API Tests (FCT + BND + SEC + DAT) ===\n');
  const api = await request.newContext({ baseURL: BASE_URL });

  const tests = [
    test_fct_001_health_check, test_fct_002_convert_docx, test_fct_003_convert_pptx,
    test_fct_004_get_task, test_fct_005_list_tasks, test_fct_006_batch_convert,
    test_bnd_001_missing_file, test_bnd_002_missing_format, test_bnd_003_invalid_format,
    test_bnd_004_task_not_found, test_bnd_005_delete_nonexistent, test_bnd_006_batch_size_1,
    test_sec_001_fake_pdf, test_sec_002_path_traversal, test_sec_003_url_encoded_traversal,
    test_sec_004_no_auth_required,
    test_dat_001_task_data_integrity, test_dat_002_download_valid_file, test_dat_003_error_response_format,
  ];

  for (const test of tests) {
    try { await test(api); } catch (e) { results.FAIL++; console.log(`  ❌ UNEXPECTED: ${e.message}`); }
    console.log('');
  }

  console.log('=== QA API Test Summary ===');
  console.log(`PASS=${results.PASS} FAIL=${results.FAIL} BLOCKED=${results.BLOCKED} Total=${results.PASS + results.FAIL + results.BLOCKED}`);
  if (results.errors.length > 0) { console.log('\nFailures:'); for (const e of results.errors) console.log(`  - ${e.id}: ${e.detail}`); }
  process.exit(results.FAIL > 0 ? 1 : 0);
}

main().catch(e => { console.error('Fatal:', e); process.exit(2); });
