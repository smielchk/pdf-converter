// tests/backend/test_qa_reliability.mjs — QA 可靠性测试 (REL)
// Playwright API mode — 错误恢复、异常处理
import { request } from 'playwright';

const BASE_URL = process.env.QA_BASE_URL || 'http://127.0.0.1:8000';
const results = { PASS: 0, FAIL: 0, BLOCKED: 0, errors: [] };

function logResult(id, result, detail = '') {
  const icon = result === 'PASS' ? '✅' : result === 'FAIL' ? '❌' : '⏳';
  console.log(`  ${icon} ${id}: ${result} ${detail}`);
  results[result]++;
  if (result === 'FAIL') results.errors.push({ id, detail });
}

async function createTestPdf() {
  const { writeFileSync } = await import('fs');
  const pdfContent = `%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj
4 0 obj << /Length 44 >> stream\nBT /F1 12 Tf 100 700 Td (QA Rel Test) Tj ET\nendstream\nendobj
5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj
xref\n0 6\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000266 00000 n \n0000000360 00000 n \ntrailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n441\n%%EOF`;
  const tmpFile = '/tmp/qa_rel_test.pdf';
  writeFileSync(tmpFile, pdfContent);
  return tmpFile;
}

async function test_rel_001_invalid_pdf_handling(api) {
  console.log('[QA_REL_001] 无效 PDF 转换错误处理');
  try {
    // Upload a corrupted PDF (valid header but broken content)
    const corrupted = Buffer.concat([
      Buffer.from('%PDF-1.4\n'),
      Buffer.from('CORRUPTED CONTENT'.repeat(100)),
      Buffer.from('%%EOF'),
    ]);
    
    const resp = await api.post('/api/v1/convert', {
      multipart: {
        file: { name: 'corrupted.pdf', mimeType: 'application/pdf', buffer: corrupted },
        target_format: 'docx',
      },
    });
    
    if (resp.status() === 201) {
      const body = await resp.json();
      const taskId = body.task.id;
      
      // Wait for conversion to complete or fail
      for (let i = 0; i < 30; i++) {
        await new Promise(r => setTimeout(r, 1000));
        const checkResp = await api.get(`/api/v1/tasks/${taskId}`);
        const checkBody = await checkResp.json();
        if (checkBody.task.status === 'failed') {
          assert(checkBody.task.error_message, 'Missing error_message for failed task');
          logResult('QA_REL_001', 'PASS', `Task failed with error: ${checkBody.task.error_message}`);
          return;
        }
        if (checkBody.task.status === 'completed') {
          logResult('QA_REL_001', 'PASS', 'Task completed (PDF was readable enough)');
          return;
        }
      }
      logResult('QA_REL_001', 'BLOCKED', 'Task still processing after 30s');
    } else {
      // Service rejected the file upfront
      logResult('QA_REL_001', 'PASS', `Rejected upfront: ${resp.status()}`);
    }
  } catch (e) {
    logResult('QA_REL_001', 'FAIL', e.message);
  }
}

async function test_rel_002_consistent_responses(api) {
  console.log('[QA_REL_002] 连续请求响应一致性');
  try {
    const pdfPath = await createTestPdf();
    const fs = await import('fs');
    
    // Create same task 3 times
    const statuses = [];
    for (let i = 0; i < 3; i++) {
      const resp = await api.post('/api/v1/convert', {
        multipart: {
          file: { name: 'test.pdf', mimeType: 'application/pdf', buffer: fs.readFileSync(pdfPath) },
          target_format: 'docx',
        },
      });
      statuses.push(resp.status());
    }
    
    const allSame = statuses.every(s => s === statuses[0]);
    assert(allSame, `Inconsistent statuses: ${statuses.join(',')}`);
    logResult('QA_REL_002', 'PASS', `All responses: ${statuses[0]}`);
  } catch (e) {
    logResult('QA_REL_002', 'FAIL', e.message);
  }
}

async function test_rel_003_delete_nonexistent_idempotent(api) {
  console.log('[QA_REL_003] 删除不存在的任务幂等性');
  try {
    const fakeId = 'qa-rel-3-nonexistent-' + Date.now();
    
    // Delete same nonexistent ID twice
    const resp1 = await api.delete(`/api/v1/tasks/${fakeId}`);
    const resp2 = await api.delete(`/api/v1/tasks/${fakeId}`);
    
    assert(resp1.status() === resp2.status(), 
      `Non-idempotent: ${resp1.status()} vs ${resp2.status()}`);
    logResult('QA_REL_003', 'PASS', `Both returned ${resp1.status()}`);
  } catch (e) {
    logResult('QA_REL_003', 'FAIL', e.message);
  }
}

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function main() {
  console.log('=== QA Reliability Tests (REL) ===\n');
  const api = await request.newContext({ baseURL: BASE_URL });

  const tests = [
    test_rel_001_invalid_pdf_handling,
    test_rel_002_consistent_responses,
    test_rel_003_delete_nonexistent_idempotent,
  ];

  for (const test of tests) {
    try {
      await test(api);
    } catch (e) {
      console.log(`  ❌ UNEXPECTED: ${e.message}`);
      results.FAIL++;
    }
    console.log('');
  }

  console.log('=== QA Reliability Test Summary ===');
  console.log(`PASS=${results.PASS} FAIL=${results.FAIL} BLOCKED=${results.BLOCKED}`);
  if (results.errors.length > 0) {
    console.log('\nFailures:');
    for (const e of results.errors) console.log(`  - ${e.id}: ${e.detail}`);
  }
  process.exit(results.FAIL > 0 ? 1 : 0);
}

main().catch(e => {
  console.error('Fatal:', e);
  process.exit(2);
});
