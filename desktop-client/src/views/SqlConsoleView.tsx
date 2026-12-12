import { useState } from 'react';
import { Terminal, Play, ShieldCheck, ShieldAlert, Sparkles, PlusCircle } from 'lucide-react';
import { apiPost } from '../api/client';

const NL_QUESTIONS = [
  '查一下逾期超过90天但五级分类不是不良的贷款客户',
  '找出所有城投关联却打了普惠小微标签的借据',
  '核对核心表外欠息大于0且在RDM中可能漏加的贷款',
  '查找国民经济行业分类码落空值的记录及ODS源码',
  '按企业规模汇总表内正常贷款笔数与余额',
];

const PRESET_QUERIES = [
  {
    label: '查询 RDM 贷款明细宽表',
    sql: 'SELECT loan_id, cust_name, principal_bal, total_int_due, overdue_days, five_class, industry_code FROM rdm_loan_detail LIMIT 10;',
  },
  {
    label: '对比 1104 G01 本期 vs 历史',
    sql: 'SELECT c.item_code, c.item_name, h.amount AS hist_amt, c.amount AS init_amt FROM rpt_1104_g01 c LEFT JOIN rpt_1104_g01_hist h ON c.item_code = h.item_code;',
  },
  {
    label: '测试拦截：尝试 DROP TABLE',
    sql: 'DROP TABLE rdm_loan_detail;',
  },
];

export function SqlConsoleView() {
  const [question, setQuestion] = useState(NL_QUESTIONS[0]);
  const [sql, setSql] = useState(PRESET_QUERIES[0].sql);
  const [nlExplanation, setNlExplanation] = useState('');
  const [suggestedRuleName, setSuggestedRuleName] = useState('');
  const [maskPii, setMaskPii] = useState(true);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string>('');
  const [toast, setToast] = useState<string>('');
  const [running, setRunning] = useState(false);

  const handleAskNl = async (q = question) => {
    if (!q.trim()) return;
    setQuestion(q);
    setRunning(true);
    setError('');
    setToast('');
    try {
      const res = await apiPost<any>('/api/sandbox/sql/nl2sql', { question: q, execute: true, mask_pii: maskPii });
      setSql(res.sql);
      setNlExplanation(res.explanation);
      setSuggestedRuleName(res.suggested_rule_name || q);
      setResult(res.execution);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setRunning(false);
    }
  };

  const handleRunSql = async () => {
    setRunning(true);
    setError('');
    setToast('');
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

  const handleSaveAsRule = async () => {
    try {
      const res = await apiPost<any>('/api/rules', {
        rule_name: suggestedRuleName || 'AI 问数沉淀检核规则',
        regime: '1104 / EAST 5.0',
        table: 'rdm_loan_detail',
        sql,
      });
      setToast(`已将当前问数 SQL 沉淀为永久自定义检核规则 [${res.rule.rule_id}]，可在「04 监管数据质量测试」实时生效！`);
    } catch (e: any) {
      setToast(`沉淀规则失败：${e.message}`);
    }
  };

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <Terminal className="w-5 h-5 text-indigo-600" />
            AI 自然语言监管问数 (NL2SQL) & 受控只读 SQL 沙箱探查台
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            输入中文业务问题自动生成 DuckDB 只读 SQL 并脱敏执行，支持一键将探查语句沉淀为永久监管检核规则
          </p>
        </div>
        <label className="text-xs text-slate-700 flex items-center gap-1.5 cursor-pointer">
          <input type="checkbox" checked={maskPii} onChange={(e) => setMaskPii(e.target.checked)} />
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
          客户名称敏感脱敏
        </label>
      </div>

      <div className="bg-white rounded-xl border border-indigo-200 p-4 space-y-3 shadow-2xs">
        <div className="flex gap-2">
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleAskNl()}
            placeholder="用中文直接向监管数仓提问，例如：查一下逾期超过90天但五级分类不是不良的贷款客户..."
            className="flex-1 text-xs border border-slate-200 rounded-lg px-3 py-2 bg-slate-50 focus:outline-none focus:border-indigo-500"
          />
          <button
            onClick={() => handleAskNl()}
            disabled={running}
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer shrink-0"
          >
            <Sparkles className="w-3.5 h-3.5" />
            AI 自然语言问数
          </button>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {NL_QUESTIONS.map((q) => (
            <button
              key={q}
              onClick={() => handleAskNl(q)}
              className="px-2.5 py-1 rounded-md bg-indigo-50/70 hover:bg-indigo-100 text-indigo-800 text-[11px] cursor-pointer"
            >
              {q}
            </button>
          ))}
        </div>
        {nlExplanation && (
          <div className="flex items-center justify-between gap-3 p-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-900">
            <span><strong>AI 业务解读：</strong>{nlExplanation}</span>
            <button
              onClick={handleSaveAsRule}
              className="px-2.5 py-1 rounded bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] flex items-center gap-1 cursor-pointer shrink-0"
            >
              <PlusCircle className="w-3 h-3" /> 沉淀为自定义检核规则
            </button>
          </div>
        )}
        {toast && <div className="text-xs text-indigo-700 font-medium">{toast}</div>}
      </div>

      <div className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-1.5">
            {PRESET_QUERIES.map((q) => (
              <button
                key={q.label}
                onClick={() => setSql(q.sql)}
                className="px-2.5 py-1 rounded-md bg-white border border-slate-200 hover:border-indigo-300 text-[11px] text-slate-600 cursor-pointer"
              >
                {q.label}
              </button>
            ))}
          </div>
          <button
            onClick={handleRunSql}
            disabled={running}
            className="px-3.5 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Play className="w-3.5 h-3.5" />
            直接执行当前 SQL
          </button>
        </div>

        <div className="bg-slate-950 rounded-xl border border-slate-800 p-3">
          <textarea
            value={sql}
            onChange={(e) => setSql(e.target.value)}
            rows={4}
            className="w-full bg-transparent text-emerald-300 font-mono text-xs focus:outline-none resize-y"
          />
        </div>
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
