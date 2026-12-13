import { useEffect, useState } from 'react';
import {
  BookOpen,
  Scale,
  CalendarClock,
  ShieldCheck,
  Database,
  Gavel,
  ClipboardList,
  Search,
  Download,
  Copy,
  Play,
} from 'lucide-react';
import { apiGet, apiPost } from '../api/client';

type TabKey = 'code_dict' | 'gl_recon' | 'calendar' | 'linter' | 'data_factory' | 'penalties' | 'cutover';

export function ExpertToolkitView() {
  const [tab, setTab] = useState<TabKey>('code_dict');

  // Code Dict
  const [dictQ, setDictQ] = useState('');
  const [dictData, setDictData] = useState<any>(null);
  const [copiedId, setCopiedId] = useState('');

  // GL Reconcile
  const [glData, setGlData] = useState<any>(null);

  // Calendar
  const [calData, setCalData] = useState<any>(null);

  // SQL Linter
  const [lintSql, setLintSql] = useState("SELECT * FROM ods_core_loan_acct a JOIN ods_cms_contract c WHERE a.principal_bal + a.on_bs_int_due > 0");
  const [lintResult, setLintResult] = useState<any>(null);

  // Data Factory
  const [dfRows, setDfRows] = useState(30);
  const [dfRate, setDfRate] = useState(12);
  const [dfFmt, setDfFmt] = useState<'csv' | 'sql'>('csv');
  const [dfRes, setDfRes] = useState<any>(null);

  // Penalties
  const [penQ, setPenQ] = useState('');
  const [penData, setPenData] = useState<any>(null);

  // Cutover
  const [cutover, setCutover] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/expert/code-dict?q=${encodeURIComponent(dictQ)}`).then(setDictData);
  }, [dictQ]);

  useEffect(() => {
    if (tab === 'gl_recon') apiGet('/api/expert/gl-reconcile').then(setGlData);
    if (tab === 'calendar') apiGet('/api/expert/calendar').then(setCalData);
    if (tab === 'penalties') apiGet(`/api/expert/penalties?q=${encodeURIComponent(penQ)}`).then(setPenData);
    if (tab === 'cutover') apiGet('/api/expert/cutover').then(setCutover);
  }, [tab, penQ]);

  const handleCopy = (id: string, text: string) => {
    navigator.clipboard?.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(''), 1500);
  };

  const handleLint = async () => {
    const res = await apiPost('/api/expert/etl-lint', { sql: lintSql });
    setLintResult(res);
  };

  const handleGenData = async () => {
    const res = await apiPost('/api/expert/data-factory', {
      model: 'loan_detail',
      rows: dfRows,
      defect_rate_pct: dfRate,
      output_format: dfFmt,
    });
    setDfRes(res);
  };

  const handleDownloadSynth = () => {
    if (!dfRes) return;
    const blob = new Blob([dfRes.content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = dfRes.filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleToggleCutover = async (stepId: string, done: boolean) => {
    const res = await apiPost(`/api/expert/cutover/${stepId}`, { done });
    setCutover(res);
  };

  const tabs: { id: TabKey; label: string; icon: any }[] = [
    { id: 'code_dict', label: '监管码表字典', icon: BookOpen },
    { id: 'gl_recon', label: '总分试算核对', icon: Scale },
    { id: 'calendar', label: '报送SLA日历', icon: CalendarClock },
    { id: 'linter', label: 'ETL规范审查', icon: ShieldCheck },
    { id: 'data_factory', label: '仿真造数工厂', icon: Database },
    { id: 'penalties', label: '处罚判例库', icon: Gavel },
    { id: 'cutover', label: '投产割接 & SOP', icon: ClipboardList },
  ];

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div>
        <h2 className="text-lg font-bold text-slate-900">专家驻场实施工具箱（v10.0 ~ v12.0 全套提效套件）</h2>
        <p className="text-xs text-slate-500 mt-0.5">
          沉淀十年银行监管报送驻场交付经验：码表翻译、总分核对、报送 SLA 倒计时、ETL 静态审查、脱敏造数、行政处罚判例与投产割接手册一站式集成
        </p>
      </div>

      <div className="flex flex-wrap gap-1.5 border-b border-slate-200 pb-3">
        {tabs.map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 cursor-pointer transition ${
                tab === t.id ? 'bg-blue-600 text-white shadow-2xs' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {t.label}
            </button>
          );
        })}
      </div>

      {tab === 'code_dict' && (
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <div className="relative flex-1 max-w-md">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
              <input
                value={dictQ}
                onChange={(e) => setDictQ(e.target.value)}
                placeholder="搜索码表号、代码或中文（如 C3985、A0001、五级分类、币种）..."
                className="w-full pl-8 pr-3 py-2 text-xs bg-white border border-slate-200 rounded-lg"
              />
            </div>
            {dictData && (
              <span className="text-xs text-slate-500">
                已纳管 {dictData.total_catalog_tables} 套码表 · 命中 {dictData.matched_tables} 套
              </span>
            )}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            {(dictData?.items || []).map((item: any) => (
              <div key={item.code_table_id} className="bg-white rounded-xl border border-slate-200 p-4 space-y-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-mono font-bold text-blue-700 mr-2">{item.code_table_id}</span>
                    <span className="font-semibold text-slate-900">{item.name}</span>
                  </div>
                  <button
                    onClick={() => handleCopy(item.code_table_id, item.case_sql_snippet)}
                    className="px-2 py-1 rounded bg-slate-100 hover:bg-blue-50 text-slate-700 hover:text-blue-700 text-[11px] flex items-center gap-1 cursor-pointer"
                  >
                    <Copy className="w-3 h-3" />
                    {copiedId === item.code_table_id ? '已复制 SQL' : '复制 CASE SQL'}
                  </button>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {item.values.slice(0, 10).map((v: any) => (
                    <span key={v.code} className="px-2 py-0.5 rounded bg-slate-50 border border-slate-200 font-mono text-[11px]">
                      <strong className="text-blue-700">{v.code}</strong> {v.label}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'gl_recon' && glData && (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          <div className="px-4 py-3 bg-slate-50 border-b border-slate-200 flex items-center justify-between text-xs">
            <span className="font-bold text-slate-800">总账科目余额 vs RDM/EAST 明细汇总试算核对</span>
            <span className="font-mono font-semibold text-blue-700">
              平衡率 {glData.balance_rate_pct}% ({glData.balanced_count}/{glData.total_subjects})
            </span>
          </div>
          <table className="w-full text-xs">
            <thead className="bg-slate-50/70 text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-2.5 px-3 text-left">会计科目</th>
                <th className="py-2.5 px-3 text-right">总账余额 (元)</th>
                <th className="py-2.5 px-3 text-right">明细汇总 (元)</th>
                <th className="py-2.5 px-3 text-right">总分差额</th>
                <th className="py-2.5 px-3 text-center">状态</th>
                <th className="py-2.5 px-3 text-left">AI 诊断</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {glData.rows.map((r: any) => (
                <tr key={r.subject_code}>
                  <td className="py-3 px-3">
                    <div className="font-mono font-bold text-slate-900">{r.subject_code}</div>
                    <div className="text-[11px] text-slate-500">{r.subject_name}</div>
                  </td>
                  <td className="py-3 px-3 text-right font-mono">{Number(r.gl_balance).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</td>
                  <td className="py-3 px-3 text-right font-mono">{Number(r.detail_sum).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</td>
                  <td className={`py-3 px-3 text-right font-mono font-bold ${r.delta !== 0 ? 'text-rose-600' : 'text-emerald-600'}`}>
                    {Number(r.delta).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                  </td>
                  <td className="py-3 px-3 text-center">
                    <span className={`px-2 py-0.5 rounded-full text-[11px] ${r.status === 'BALANCED' ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>
                      {r.status === 'BALANCED' ? '总分平衡' : '总分不平'}
                    </span>
                  </td>
                  <td className="py-3 px-3 text-slate-600">{r.diagnosis}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'calendar' && calData && (
        <div className="space-y-2.5">
          {calData.events.map((e: any) => (
            <div key={e.id} className="bg-white rounded-xl border border-slate-200 p-4 flex items-center justify-between gap-4 text-xs">
              <div>
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-semibold">{e.regime}</span>
                  <span className="font-bold text-slate-900 text-sm">{e.title}</span>
                </div>
                <div className="text-slate-500 mt-1">
                  周期：{e.frequency} ｜ 负责人：{e.owner} ｜ 关联批次：<span className="font-mono">{e.linked_batch}</span>
                </div>
              </div>
              <div className="text-right shrink-0">
                <div className={`text-lg font-bold font-mono ${e.sla_level === 'CRITICAL' ? 'text-rose-600' : 'text-blue-600'}`}>
                  剩余 {e.days_left} 天
                </div>
                <div className="text-[11px] text-slate-400">截止：{e.due_date}</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'linter' && (
        <div className="space-y-4">
          <div className="bg-slate-950 rounded-xl border border-slate-800 p-4 space-y-2">
            <div className="flex items-center justify-between text-xs text-slate-300">
              <span>粘贴任意银行监管 ETL SQL 进行 9 项生产规范静态审查</span>
              <button onClick={handleLint} className="px-3.5 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-medium flex items-center gap-1 cursor-pointer">
                <Play className="w-3.5 h-3.5" /> 开始 SQL 规范审查
              </button>
            </div>
            <textarea
              value={lintSql}
              onChange={(e) => setLintSql(e.target.value)}
              rows={5}
              className="w-full bg-slate-900 text-emerald-300 font-mono text-xs p-3 rounded-lg focus:outline-none"
            />
          </div>
          {lintResult && (
            <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-bold text-sm text-slate-900">审查评分：{lintResult.score} / 100 · {lintResult.grade}</span>
                <span className="text-slate-500">共发现 {lintResult.issue_count} 项规范问题</span>
              </div>
              <div className="space-y-2">
                {lintResult.issues.map((i: any) => (
                  <div key={i.rule_id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 space-y-1">
                    <div className="flex items-center gap-2 font-semibold">
                      <span className={`px-1.5 py-0.5 rounded text-[10px] ${i.severity === 'ERROR' ? 'bg-rose-100 text-rose-700' : 'bg-amber-100 text-amber-800'}`}>
                        {i.severity}
                      </span>
                      <span className="font-mono text-slate-700">{i.rule_id}</span>
                      <span className="text-slate-900">{i.message}</span>
                    </div>
                    <div className="text-emerald-700">修复建议：{i.fix}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {tab === 'data_factory' && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4 text-xs">
          <div className="flex flex-wrap items-center gap-3">
            <label className="flex items-center gap-1.5">
              生成行数：
              <input type="number" value={dfRows} onChange={(e) => setDfRows(Number(e.target.value))} className="border border-slate-200 rounded px-2 py-1 w-20 font-mono" />
            </label>
            <label className="flex items-center gap-1.5">
              缺陷注入率 (%)：
              <input type="number" value={dfRate} onChange={(e) => setDfRate(Number(e.target.value))} className="border border-slate-200 rounded px-2 py-1 w-20 font-mono" />
            </label>
            <select value={dfFmt} onChange={(e) => setDfFmt(e.target.value as any)} className="border border-slate-200 rounded px-2.5 py-1 bg-slate-50">
              <option value="csv">CSV 表格 (.csv)</option>
              <option value="sql">INSERT SQL 脚本 (.sql)</option>
            </select>
            <button onClick={handleGenData} className="px-4 py-1.5 rounded-lg bg-blue-600 text-white font-medium cursor-pointer">
              生成脱敏仿真测试集
            </button>
            {dfRes && (
              <button onClick={handleDownloadSynth} className="px-3.5 py-1.5 rounded-lg bg-emerald-600 text-white font-medium flex items-center gap-1 cursor-pointer">
                <Download className="w-3.5 h-3.5" /> 下载 {dfRes.filename}
              </button>
            )}
          </div>
          {dfRes && (
            <div className="space-y-2">
              <div className="text-slate-600">
                已生成 <strong>{dfRes.rows_generated}</strong> 行脱敏仿真银行数据（精准注入 <strong>{dfRes.injected_defects}</strong> 笔边界缺陷样本）：
              </div>
              <pre className="bg-slate-950 text-emerald-300 font-mono text-[11px] p-3 rounded-lg overflow-auto max-h-64">
                {dfRes.content.slice(0, 2200)}
              </pre>
            </div>
          )}
        </div>
      )}

      {tab === 'penalties' && (
        <div className="space-y-3">
          <input
            value={penQ}
            onChange={(e) => setPenQ(e.target.value)}
            placeholder="搜索监管行政处罚案例（如 五级分类、普惠、EAST、关联交易、绿色信贷）..."
            className="w-full max-w-md px-3 py-2 text-xs bg-white border border-slate-200 rounded-lg"
          />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {(penData?.items || []).map((p: any) => (
              <div key={p.case_id} className="bg-white rounded-xl border border-slate-200 p-4 space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-bold text-slate-500">{p.case_id} · {p.regime}</span>
                  <span className="px-2 py-0.5 rounded-full bg-rose-100 text-rose-700 font-bold">参考罚金 ¥{p.fine_wan} 万</span>
                </div>
                <div className="font-bold text-slate-900">{p.violation}</div>
                <div className="text-slate-500">依据：{p.basis}</div>
                <div className="p-2 rounded bg-emerald-50 border border-emerald-200 text-emerald-900">实施防线：{p.lesson}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'cutover' && cutover && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 text-xs">
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-bold text-sm text-slate-900">投产割接 Runbook（准备度 {cutover.progress_pct}%）</span>
              <a
                href="/api/expert/cutover/export.docx"
                className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white font-medium flex items-center gap-1"
              >
                <Download className="w-3.5 h-3.5" /> 导出割接方案 (.docx)
              </a>
            </div>
            <div className="space-y-2">
              {cutover.steps.map((s: any) => (
                <label key={s.id} className="flex items-start gap-2.5 p-2.5 rounded-lg border border-slate-200 hover:bg-slate-50 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={s.done}
                    onChange={(e) => handleToggleCutover(s.id, e.target.checked)}
                    className="mt-0.5 accent-blue-600"
                  />
                  <div>
                    <div className="font-semibold text-slate-800">{s.phase} · {s.title}</div>
                    <div className="text-[11px] text-slate-400 mt-0.5">责任人：{s.owner} ｜ 预计 {s.est_min} 分钟</div>
                  </div>
                </label>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="font-bold text-sm text-slate-900">现场高频错误码 SOP 排查手册</div>
            <div className="space-y-2.5">
              {cutover.sop_playbook.map((s: any) => (
                <div key={s.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-bold text-blue-700">{s.code}</span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-200 text-slate-700">{s.category}</span>
                  </div>
                  <div className="font-semibold text-slate-800">{s.symptom}</div>
                  <div className="text-slate-500">根因：{s.cause}</div>
                  <div className="text-emerald-800">标准处置：{s.resolution}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
