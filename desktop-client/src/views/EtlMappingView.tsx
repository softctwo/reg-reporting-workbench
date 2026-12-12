import { useEffect, useState } from 'react';
import { DatabaseZap, Sparkles, Play, CheckCircle2, XCircle, ShieldAlert, Download, GitCompare } from 'lucide-react';
import { apiGet, apiPost } from '../api/client';
import type { HitlRequest } from '../types';

interface Props {
  refreshKey: number;
  hitlRequests: HitlRequest[];
  onRefreshAll: () => void;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function EtlMappingView({ refreshKey, hitlRequests, onRefreshAll, onRunAgent }: Props) {
  const [mappings, setMappings] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<string>('IT-MAP-002');
  const [preview, setPreview] = useState<any>(null);
  const [execResult, setExecResult] = useState<any>(null);
  const [msg, setMsg] = useState<string>('');
  const [editExpr, setEditExpr] = useState<string>('');
  const [diffPreview, setDiffPreview] = useState<any>(null);

  useEffect(() => {
    apiGet<{ mappings: any[] }>('/api/workspace/mappings').then((res) => setMappings(res.mappings));
  }, [refreshKey]);

  useEffect(() => {
    if (selectedId) {
      apiGet(`/api/sandbox/etl/${selectedId}?use_recommended=true`).then(setPreview).catch(console.error);
      const cur = mappings.find((m) => m.id === selectedId);
      if (cur) setEditExpr(cur.transform_expr);
      setDiffPreview(null);
    }
  }, [selectedId, refreshKey, mappings]);

  const handlePreviewDiff = async () => {
    const res = await apiPost<any>('/api/sandbox/etl/preview-diff', {
      mapping_id: selectedId,
      candidate_expr: editExpr,
    });
    setDiffPreview(res);
  };

  const approvedToken = hitlRequests.find(
    (r) =>
      r.status === 'APPROVED' &&
      r.action_type === 'etl_write_sandbox' &&
      r.preview_payload?.mapping_id === selectedId
  )?.token;

  const handleApplyFix = async () => {
    setMsg('');
    try {
      const res = await apiPost<any>('/api/sandbox/etl/execute', {
        mapping_id: selectedId,
        apply_recommended: true,
        hitl_token: approvedToken,
      });
      setExecResult(res);
      setMsg(`已通过 HITL 令牌校验并在 DuckDB 沙箱重跑 ${selectedId}，受影响 ${res.rows_affected} 行（耗时 ${res.elapsed_ms}ms），下游质量测试与比对数据已实时刷新！`);
      onRefreshAll();
    } catch (e: any) {
      setMsg(`执行被安全门禁拦截：${e.message}（请先点击“AI 生成 ETL 并发起 HITL 审批”，在右侧办公智能体面板批准后再执行）`);
    }
  };

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-slate-900">03 IT-Mapping 映射规范、ETL 自动开发与造数验证沙箱</h2>
          <p className="text-xs text-slate-500 mt-0.5">读取 IT-Mapping 自动生成 SQL，构造边界合成测试数据试跑；写入沙箱 RDM/RPT 强制受 HITL 门禁保护</p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <a
            href="/api/workspace/mappings/export.xlsx"
            className="px-3 py-2 rounded-lg bg-white hover:bg-slate-50 border border-slate-300 text-slate-700 text-xs font-medium flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5 text-emerald-600" />
            导出 Excel
          </a>
          <button
            onClick={() => onRunAgent('03_etl_synth_engineer', { mapping_id: selectedId })}
            className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5" />
            AI 生成 ETL & 发起 HITL 审批
          </button>
          <button
            onClick={handleApplyFix}
            className={`px-3.5 py-2 rounded-lg text-xs font-medium flex items-center gap-1.5 cursor-pointer ${
              approvedToken
                ? 'bg-emerald-600 hover:bg-emerald-700 text-white'
                : 'bg-slate-200 text-slate-600 hover:bg-slate-300'
            }`}
          >
            <Play className="w-3.5 h-3.5" />
            {approvedToken ? '已获批：立即写入沙箱重跑' : '写入沙箱 (需先 HITL 签批)'}
          </button>
        </div>
      </div>

      {msg && (
        <div className="p-3 rounded-lg text-xs bg-indigo-50 border border-indigo-200 text-indigo-900 flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 shrink-0 text-indigo-600" />
          <span>{msg}</span>
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <table className="w-full text-xs">
          <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
            <tr>
              <th className="text-left py-2.5 px-3">编号</th>
              <th className="text-left py-2.5 px-3">映射名称</th>
              <th className="text-left py-2.5 px-3">源表 → 目标表</th>
              <th className="text-left py-2.5 px-3">关联条款</th>
              <th className="text-left py-2.5 px-3">状态</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {mappings.map((m) => (
              <tr
                key={m.id}
                onClick={() => setSelectedId(m.id)}
                className={`cursor-pointer transition ${selectedId === m.id ? 'bg-indigo-50/70' : 'hover:bg-slate-50'}`}
              >
                <td className="py-2.5 px-3 font-mono font-bold text-indigo-700">{m.id}</td>
                <td className="py-2.5 px-3 font-medium text-slate-800">{m.name}</td>
                <td className="py-2.5 px-3 font-mono text-slate-600">{m.source_table} → {m.target_table}</td>
                <td className="py-2.5 px-3 font-mono text-slate-500">{m.policy_ref}</td>
                <td className="py-2.5 px-3">
                  <span
                    className={`px-2 py-0.5 rounded-full text-[11px] font-medium ${
                      m.status.includes('缺陷')
                        ? 'bg-rose-100 text-rose-700'
                        : m.status.includes('复核')
                        ? 'bg-amber-100 text-amber-700'
                        : 'bg-emerald-100 text-emerald-700'
                    }`}
                  >
                    {m.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {preview && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2.5 text-xs">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-slate-800 flex items-center gap-1.5">
                <GitCompare className="w-4 h-4 text-indigo-600" />
                IT-Mapping 表达式在线编辑与 DuckDB 沙箱 Dry-Run Diff ({selectedId})
              </span>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => {
                    const cur = mappings.find((m) => m.id === selectedId);
                    if (cur) setEditExpr(cur.recommended_expr);
                  }}
                  className="px-2.5 py-1 rounded bg-indigo-50 text-indigo-700 hover:bg-indigo-100 cursor-pointer"
                >
                  一键填入 AI 推荐修复式
                </button>
                <button
                  onClick={handlePreviewDiff}
                  className="px-3 py-1 rounded bg-slate-900 hover:bg-slate-800 text-white cursor-pointer"
                >
                  沙箱试跑并对比 SQL Diff
                </button>
              </div>
            </div>
            <textarea
              value={editExpr}
              onChange={(e) => setEditExpr(e.target.value)}
              rows={2}
              className="w-full font-mono text-xs border border-slate-200 rounded-lg p-2.5 bg-slate-50"
            />
            {diffPreview && (
              <div className={`p-3 rounded-lg border text-xs ${diffPreview.valid ? 'bg-emerald-50/70 border-emerald-200 text-emerald-900' : 'bg-rose-50 border-rose-200 text-rose-800'}`}>
                {diffPreview.valid ? (
                  <div>
                    <strong>Dry-Run 试跑通过：</strong> 预览 {diffPreview.rows_previewed} 行 · 含空值行数 {diffPreview.null_rows_count} · 耗时 {diffPreview.elapsed_ms} ms
                  </div>
                ) : (
                  <div><strong>SQL 语法校验失败：</strong> {diffPreview.error}</div>
                )}
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="bg-slate-950 rounded-xl border border-slate-800 p-4 text-slate-100 space-y-2">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span className="flex items-center gap-1.5 font-semibold text-sky-400">
                <DatabaseZap className="w-4 h-4" />
                AI 生成推荐修复版 ETL SQL ({preview.generated.mapping_id})
              </span>
              <span>DuckDB / ANSI SQL</span>
            </div>
            <pre className="text-xs leading-relaxed text-emerald-300 overflow-x-auto p-2 bg-slate-900 rounded-lg">
              {preview.generated.sql_code}
            </pre>
            {execResult && (
              <div className="text-[11px] text-sky-300 pt-1">
                沙箱试跑完成：输出 {execResult.rows_affected} 行 · 耗时 {execResult.elapsed_ms} ms
              </div>
            )}
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-800">边界合成造数验证用例 (Synthetic Test Cases)</span>
              <span className="text-xs text-slate-500">
                通过 {preview.synthetic.passed_cases} / {preview.synthetic.total_cases}
              </span>
            </div>
            <div className="space-y-2">
              {preview.synthetic.cases.map((c: any) => (
                <div key={c.case_id} className="p-2.5 rounded-lg border border-slate-200 bg-slate-50/70 text-xs flex items-start justify-between gap-2">
                  <div>
                    <div className="font-semibold text-slate-800">
                      {c.case_id} · {c.scenario}
                    </div>
                    <div className="text-[11px] text-slate-500 mt-0.5">
                      行业码: <span className="font-mono">{c.src_industry_code}</span> ｜ 表内欠息: {c.on_bs_int_due} ｜ 表外欠息: {c.off_bs_int_due}
                    </div>
                    <div className="text-[11px] text-slate-600 mt-0.5">预期：{c.expected}</div>
                  </div>
                  {c.status === 'PASS' ? (
                    <span className="flex items-center gap-1 text-emerald-700 bg-emerald-100 px-2 py-0.5 rounded-full text-[11px] shrink-0">
                      <CheckCircle2 className="w-3 h-3" /> PASS
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-rose-700 bg-rose-100 px-2 py-0.5 rounded-full text-[11px] shrink-0">
                      <XCircle className="w-3 h-3" /> FAIL
                    </span>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
        </div>
      )}
    </div>
  );
}
