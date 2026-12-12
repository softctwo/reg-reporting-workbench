import { useState } from 'react';
import { Terminal, Play, ShieldCheck, ShieldAlert } from 'lucide-react';
import { apiPost } from '../api/client';

const PRESET_QUERIES = [
  {
    label: '查询 RDM 贷款明细宽表 (含脱敏)',
    sql: 'SELECT loan_id, cust_name, principal_bal, total_int_due, overdue_days, five_class, industry_code FROM rdm_loan_detail LIMIT 10;',
  },
  {
    label: '排查 EAST 5.0 行业码空值记录',
    sql: 'SELECT xdjjh, khmc, dkye, industry_code FROM rpt_east5_xdjj WHERE industry_code IS NULL;',
  },
  {
    label: '对比 1104 G01 本期 vs 历史快照',
    sql: 'SELECT c.item_code, c.item_name, h.amount AS hist_amt, c.amount AS init_amt FROM rpt_1104_g01 c LEFT JOIN rpt_1104_g01_hist h ON c.item_code = h.item_code;',
  },
  {
    label: '测试安全拦截：尝试 DROP TABLE',
    sql: 'DROP TABLE rdm_loan_detail;',
  },
];

export function SqlConsoleView() {
  const [sql, setSql] = useState(PRESET_QUERIES[0].sql);
  const [maskPii, setMaskPii] = useState(true);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string>('');
  const [running, setRunning] = useState(false);

  const handleRun = async () => {
    setRunning(true);
    setError('');
    try {
      const res = await apiPost('/api/sandbox/sql/query', { sql, mask_pii: maskPii, limit: 50 });
      setResult(res);
    } catch (e: any) {
      setResult(null);
      setError(e.message);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <Terminal className="w-5 h-5 text-indigo-600" />
            服务端数仓沙箱 SQL 探查台（受控只读 · 自动脱敏）
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            直接探查 DuckDB 沙箱内 ODS / RDM / RPT 三层数据；架构层强制阻断任何 DDL/DML 写指令并全量写入审计账本
          </p>
        </div>
        <div className="flex items-center gap-3">
          <label className="text-xs text-slate-700 flex items-center gap-1.5 cursor-pointer">
            <input type="checkbox" checked={maskPii} onChange={(e) => setMaskPii(e.target.checked)} />
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
            客户名称敏感脱敏
          </label>
          <button
            onClick={handleRun}
            disabled={running}
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Play className="w-3.5 h-3.5" />
            执行只读查询
          </button>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {PRESET_QUERIES.map((q) => (
          <button
            key={q.label}
            onClick={() => setSql(q.sql)}
            className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 hover:border-indigo-300 text-xs text-slate-700 cursor-pointer"
          >
            {q.label}
          </button>
        ))}
      </div>

      <div className="bg-slate-950 rounded-xl border border-slate-800 p-3">
        <textarea
          value={sql}
          onChange={(e) => setSql(e.target.value)}
          rows={4}
          className="w-full bg-transparent text-emerald-300 font-mono text-xs focus:outline-none resize-y"
        />
      </div>

      {error && (
        <div className="p-3.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-rose-600 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {result && (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          <div className="px-4 py-2.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between text-xs text-slate-600">
            <span>返回 {result.rows.length} / {result.total_rows} 行</span>
            <span>耗时 {result.elapsed_ms} ms · 脱敏模式：{result.mask_pii ? '已开启' : '未开启'}</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="bg-slate-50/70 text-slate-500 border-b border-slate-200">
                <tr>
                  {result.columns.map((c: string) => (
                    <th key={c} className="text-left py-2 px-3 font-mono">{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {result.rows.map((row: any, idx: number) => (
                  <tr key={idx} className="hover:bg-slate-50">
                    {result.columns.map((c: string) => (
                      <td key={c} className="py-2 px-3 font-mono text-slate-800 whitespace-nowrap">
                        {row[c] === null || row[c] === undefined ? <span className="text-rose-500">NULL</span> : String(row[c])}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
