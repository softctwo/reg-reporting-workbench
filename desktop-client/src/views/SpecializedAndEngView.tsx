import { useEffect, useState } from 'react';
import {
  Landmark,
  Wrench,
  ClipboardCheck,
  Radar,
  RefreshCw,
  FileDown,
  Search,
  GitBranch,
  Gauge,
  CheckCircle2,
  AlertTriangle,
  ShieldCheck,
} from 'lucide-react';
import { apiGet, apiPost } from '../api/client';

type TabKey = 'specialized' | 'engineering' | 'collab' | 'patrol';

export function SpecializedAndEngView({ refreshKey }: { refreshKey: number }) {
  const [tab, setTab] = useState<TabKey>('specialized');
  const [loading, setLoading] = useState(false);

  // Train 1 (v33-v37)
  const [rwa, setRwa] = useState<any>(null);
  const [lpr, setLpr] = useState<any>(null);
  const [cr2, setCr2] = useState<any>(null);
  const [green, setGreen] = useState<any>(null);
  const [matrix, setMatrix] = useState<any>(null);

  // Train 2 (v38-v42)
  const [lineageSql, setLineageSql] = useState(
    "INSERT INTO rpt_east5_xdjj\nSELECT a.loan_id AS xdjjh,\n       b.cust_name AS khmc,\n       a.principal_bal AS dkye,\n       COALESCE(a.industry_code, 'F5199') AS industry_code\nFROM ods_core_loan a\nLEFT JOIN ods_cust_cif b ON a.cust_id = b.cust_id"
  );
  const [lineageRes, setLineageRes] = useState<any>(null);
  const [cleansing, setCleansing] = useState<any>(null);
  const [cpm, setCpm] = useState<any>(null);
  const [masking, setMasking] = useState<any>(null);

  // Train 3 (v43-v47)
  const [uat, setUat] = useState<any>(null);
  const [crs, setCrs] = useState<any>(null);
  const [crTitle, setCrTitle] = useState('');
  const [crRequester, setCrRequester] = useState('总行风控部');
  const [kbQuery, setKbQuery] = useState('');
  const [kbList, setKbList] = useState<any[]>([]);
  const [envDiff, setEnvDiff] = useState<any>(null);

  // Train 4 (v48-v50)
  const [patrol, setPatrol] = useState<any>(null);
  const [targetRows, setTargetRows] = useState(1000000);
  const [bench, setBench] = useState<any>(null);
  const [timeline, setTimeline] = useState<any[]>([]);

  const loadSpecialized = async () => {
    setLoading(true);
    try {
      const [a, b, c, d, e] = await Promise.all([
        apiGet('/api/specialized/rwa-car'),
        apiGet('/api/specialized/lpr-pricing'),
        apiGet('/api/specialized/credit-bureau'),
        apiGet('/api/specialized/green-inclusive'),
        apiGet('/api/specialized/reconcile-matrix'),
      ]);
      setRwa(a);
      setLpr(b);
      setCr2(c);
      setGreen(d);
      setMatrix(e);
    } finally {
      setLoading(false);
    }
  };

  const loadEngineering = async () => {
    setLoading(true);
    try {
      const [cln, cpmRes, msk] = await Promise.all([
        apiGet('/api/engineering/cleansing-patch'),
        apiGet('/api/engineering/batch-cpm'),
        apiGet('/api/engineering/masking-preview'),
      ]);
      setCleansing(cln);
      setCpm(cpmRes);
      setMasking(msk);
    } finally {
      setLoading(false);
    }
  };

  const loadCollab = async () => {
    setLoading(true);
    try {
      const [u, cr, kb, env] = await Promise.all([
        apiGet('/api/delivery-collab/uat-cases'),
        apiGet('/api/delivery-collab/change-requests'),
        apiGet<{ entries: any[] }>(`/api/delivery-collab/playbook?q=${encodeURIComponent(kbQuery)}`),
        apiGet('/api/delivery-collab/env-config-diff'),
      ]);
      setUat(u);
      setCrs(cr);
      setKbList(kb.entries || []);
      setEnvDiff(env);
    } finally {
      setLoading(false);
    }
  };

  const loadPatrol = async () => {
    setLoading(true);
    try {
      const [p, b, t] = await Promise.all([
        apiGet('/api/patrol/run'),
        apiPost('/api/patrol/load-benchmark', { target_rows: targetRows }),
        apiGet<{ events: any[] }>('/api/patrol/timeline?limit=25'),
      ]);
      setPatrol(p);
      setBench(b);
      setTimeline(t.events || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (tab === 'specialized') loadSpecialized();
    else if (tab === 'engineering') loadEngineering();
    else if (tab === 'collab') loadCollab();
    else loadPatrol();
  }, [tab, refreshKey]);

  const handleParseLineage = async () => {
    const res = await apiPost('/api/engineering/sql-lineage', { sql: lineageSql });
    setLineageRes(res);
  };

  const handleToggleUat = async (caseId: string, nextStatus: string) => {
    const res = await apiPost(`/api/delivery-collab/uat-cases/${caseId}/status`, { status: nextStatus });
    setUat(res);
  };

  const handleCreateCr = async () => {
    if (!crTitle.trim()) return;
    await apiPost('/api/delivery-collab/change-requests', {
      title: crTitle.trim(),
      requester: crRequester,
      impact_tables: 3,
    });
    setCrTitle('');
    const cr = await apiGet('/api/delivery-collab/change-requests');
    setCrs(cr);
  };

  const handleSearchKb = async (q: string) => {
    setKbQuery(q);
    const kb = await apiGet<{ entries: any[] }>(`/api/delivery-collab/playbook?q=${encodeURIComponent(q)}`);
    setKbList(kb.entries || []);
  };

  const handleDownloadClosure = async () => {
    const resp = await fetch('/api/delivery-collab/closure-report.docx', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ project_name: '2026年Q4 1104/EAST 5.0 监管报送项目' }),
    });
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'RegPilot_UAT验收签字单与结项报告.docx';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleRunBenchmark = async () => {
    const b = await apiPost('/api/patrol/load-benchmark', { target_rows: targetRows });
    setBench(b);
  };

  return (
    <div className="p-6 space-y-5 max-w-7xl mx-auto">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900">专题监管与工程治理中心</h1>
            <span className="text-xs px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 font-medium">
              v33.0 — v52.0 全景工程套件
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            新资本办法 RWA / LPR 利率定价 / 二代征信 / 绿色普惠、字段级 SQL 血缘 & 夜间跑批关键路径、UAT 签收结项与 10 项全链路智能巡检
          </p>
        </div>

        <button
          onClick={() => {
            if (tab === 'specialized') loadSpecialized();
            else if (tab === 'engineering') loadEngineering();
            else if (tab === 'collab') loadCollab();
            else loadPatrol();
          }}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700 cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-blue-600' : ''}`} />
          <span>刷新数据</span>
        </button>
      </div>

      {/* Sub-navigation */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {[
          { id: 'specialized' as TabKey, label: '专项监管测算 (v33-v37)', icon: Landmark },
          { id: 'engineering' as TabKey, label: 'ETL 工程与血缘治理 (v38-v42)', icon: Wrench },
          { id: 'collab' as TabKey, label: '现场验收与协同闭环 (v43-v47)', icon: ClipboardCheck },
          { id: 'patrol' as TabKey, label: '智能巡检与性能压测 (v48-v50)', icon: Radar },
        ].map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-medium transition cursor-pointer ${
                active
                  ? 'bg-blue-600 text-white shadow-2xs'
                  : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{t.label}</span>
            </button>
          );
        })}
      </div>

      {/* TAB 1: SPECIALIZED (v33-v37) */}
      {tab === 'specialized' && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">v33 新CAR 资本充足率</div>
              <div className="text-2xl font-bold text-emerald-600 mt-1">{rwa?.capital_adequacy_ratio_pct ?? '-'}%</div>
              <div className="text-[11px] text-slate-400">一级资本 {rwa?.tier1_capital_ratio_pct ?? '-'}%</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">v34 LPR 加权平均利率</div>
              <div className="text-2xl font-bold text-blue-600 mt-1">{lpr?.weighted_avg_rate_pct ?? '-'}%</div>
              <div className="text-[11px] text-rose-500">倒挂/异常 {lpr?.anomaly_count ?? 0} 笔</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">v35 二代征信通过率</div>
              <div className="text-2xl font-bold text-amber-600 mt-1">{cr2?.pass_rate_pct ?? '-'}%</div>
              <div className="text-[11px] text-slate-400">触发违规 {cr2?.violation_count ?? 0} 条</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">v36 绿色信贷占比</div>
              <div className="text-2xl font-bold text-emerald-600 mt-1">{green?.green_finance?.share_pct ?? '-'}%</div>
              <div className="text-[11px] text-slate-400">普惠小微增速 {green?.inclusive_sme?.yoy_growth_pct ?? '-'}%</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">v37 三制度硬勾稽</div>
              <div className="text-2xl font-bold text-slate-800 mt-1">
                {matrix ? `${matrix.pass_count}/${matrix.total_checks}` : '-'}
              </div>
              <div className="text-[11px] text-slate-400">不平项 {matrix?.mismatch_count ?? 0}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* v33 RWA Top Exposures */}
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">v33 · 新资本办法权重法 RWA 耗用 Top 贷款</h2>
              <table className="w-full text-xs">
                <thead className="bg-slate-50 text-slate-500 border-y border-slate-200">
                  <tr>
                    <th className="text-left py-1.5 px-2">借据/客户</th>
                    <th className="text-left py-1.5 px-2">权重分档</th>
                    <th className="text-right py-1.5 px-2">RWA(元)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(rwa?.top_rwa_exposures || []).slice(0, 6).map((x: any) => (
                    <tr key={x.loan_id}>
                      <td className="py-1.5 px-2 font-mono">{x.loan_id} · {x.cust_name}</td>
                      <td className="py-1.5 px-2 text-slate-600">{x.weight_bucket}</td>
                      <td className="py-1.5 px-2 text-right font-mono font-semibold text-blue-700">
                        {Number(x.rwa).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* v37 Cross-Sheet Reconcile Matrix */}
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">v37 · 1104 / EAST 5.0 / 金数 / 总账跨报表勾稽矩阵</h2>
              <div className="space-y-2">
                {(matrix?.checks || []).map((c: any) => (
                  <div key={c.rule_id} className="p-2.5 rounded-lg border border-slate-100 bg-slate-50 text-xs flex items-center justify-between">
                    <div>
                      <div className="font-semibold text-slate-800">{c.rule_id} · {c.formula}</div>
                      <div className="text-[11px] text-slate-500 mt-0.5">
                        左值 ¥{Number(c.left_val).toLocaleString()} vs 右值 ¥{Number(c.right_val).toLocaleString()}
                      </div>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                        c.status === 'PASS' ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-rose-50 text-rose-700 border border-rose-200'
                      }`}
                    >
                      {c.status === 'PASS' ? '勾稽一致' : `差额 ¥${Number(c.diff).toLocaleString()}`}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* v35 Credit Bureau Violations */}
            <div className="bg-white rounded-xl border border-slate-200 p-4 lg:col-span-2">
              <h2 className="text-sm font-semibold text-slate-800 mb-2">v35 · 二代征信报文段校验违规明细</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {(cr2?.violations || []).map((v: any, idx: number) => (
                  <div key={idx} className="p-2.5 rounded-lg border border-amber-200 bg-amber-50/50 text-xs">
                    <div className="font-mono font-semibold text-amber-900">
                      [{v.rule_code}] {v.loan_id} · {v.segment}
                    </div>
                    <div className="text-slate-700 mt-0.5">{v.detail}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: ENGINEERING (v38-v42) */}
      {tab === 'engineering' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* v38 Column-Level SQL Lineage */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800 flex items-center gap-1.5">
                <GitBranch className="w-4 h-4 text-blue-600" />
                v38 · 字段级 SQL 血缘静态解析器
              </h2>
              <button
                onClick={handleParseLineage}
                className="px-3 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white text-xs cursor-pointer"
              >
                解析字段血缘
              </button>
            </div>
            <textarea
              value={lineageSql}
              onChange={(e) => setLineageSql(e.target.value)}
              rows={5}
              className="w-full font-mono text-xs p-2.5 rounded-lg border border-slate-200 bg-slate-50"
            />
            {lineageRes && (
              <div className="bg-blue-50/50 border border-blue-200 rounded-lg p-3 text-xs space-y-1">
                <div className="font-semibold text-blue-900">
                  目标表：{lineageRes.target_table} ← 源表：{(lineageRes.source_tables || []).join(', ')}
                </div>
                {(lineageRes.column_lineage || []).map((c: any) => (
                  <div key={c.target_column} className="font-mono text-[11px] flex justify-between text-slate-700">
                    <span>{c.source_columns} → <b>{c.target_column}</b></span>
                    <span className="text-blue-600">{c.transform_type}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* v40 Batch DAG CPM */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">v40 · 夜间 T+1 跑批关键路径 (CPM) 分析</h2>
              <span className="text-xs px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
                总耗时 {cpm?.total_duration_min ?? '-'} 分钟 ({cpm?.sla_status})
              </span>
            </div>
            <div className="space-y-1.5 max-h-60 overflow-y-auto">
              {(cpm?.jobs || []).map((j: any) => (
                <div
                  key={j.id}
                  className={`flex items-center justify-between text-xs px-3 py-1.5 rounded-lg border ${
                    j.on_critical_path ? 'bg-rose-50/70 border-rose-200' : 'bg-slate-50 border-slate-100'
                  }`}
                >
                  <span className="font-medium text-slate-800">
                    {j.on_critical_path ? '🔥 ' : ''}{j.name}
                  </span>
                  <span className="font-mono text-slate-500">
                    T+{j.early_start_min}m → T+{j.early_finish_min}m ({j.duration_min}m)
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* v39 Cleansing Patch */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2">
            <h2 className="text-sm font-semibold text-slate-800">
              v39 · 脏数据扫描与可回滚清洗 SQL 补丁 ({cleansing?.total_patches ?? 0} 个)
            </h2>
            {(cleansing?.patches || []).map((p: any) => (
              <div key={p.patch_id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-1">
                <div className="font-semibold text-slate-800">
                  {p.patch_id} · {p.issue}（影响 {p.affected_rows} 行）
                </div>
                <pre className="text-[11px] font-mono bg-slate-900 text-emerald-300 p-2 rounded overflow-x-auto">
                  {p.apply_sql}
                </pre>
              </div>
            ))}
          </div>

          {/* v42 Masking Preview */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2">
            <h2 className="text-sm font-semibold text-slate-800">v42 · JR/T 0197 脱敏算法实时预览（明文 vs 密文）</h2>
            <table className="w-full text-xs">
              <thead className="bg-slate-50 text-slate-500 border-y border-slate-200">
                <tr>
                  <th className="text-left py-1.5 px-2">原户名</th>
                  <th className="text-left py-1.5 px-2">脱敏户名</th>
                  <th className="text-left py-1.5 px-2">客户号令牌</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(masking?.samples || []).slice(0, 6).map((s: any) => (
                  <tr key={s.loan_id}>
                    <td className="py-1.5 px-2 text-slate-500">{s.cust_name_raw}</td>
                    <td className="py-1.5 px-2 font-semibold text-blue-700">{s.cust_name_masked}</td>
                    <td className="py-1.5 px-2 font-mono text-emerald-700">{s.cust_id_masked}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: COLLAB & UAT (v43-v47) */}
      {tab === 'collab' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* v43 UAT Matrix + v47 Closure Export */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">
                v43 · UAT 用户验收用例矩阵（通过率 {uat?.pass_rate_pct ?? 0}%）
              </h2>
              <button
                onClick={handleDownloadClosure}
                className="flex items-center gap-1 px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white text-xs cursor-pointer"
              >
                <FileDown className="w-3.5 h-3.5" />
                <span>导出结项签字单 .docx</span>
              </button>
            </div>
            <div className="space-y-1.5 max-h-64 overflow-y-auto">
              {(uat?.cases || []).map((c: any) => (
                <div key={c.id} className="flex items-center justify-between text-xs bg-slate-50 px-3 py-2 rounded-lg">
                  <div className="min-w-0 pr-2">
                    <div className="font-medium text-slate-800 truncate">{c.id} · {c.title}</div>
                    <div className="text-[11px] text-slate-400">{c.category} · {c.owner}</div>
                  </div>
                  <button
                    onClick={() => handleToggleUat(c.id, c.status === 'PASSED' ? 'PENDING' : 'PASSED')}
                    className={`px-2 py-0.5 rounded text-[10px] font-semibold cursor-pointer shrink-0 ${
                      c.status === 'PASSED' ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'
                    }`}
                  >
                    {c.status}
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* v44 Change Requests */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-800">v44 · 口径变更请求 (CR) 评估与审批流</h2>
            <div className="flex gap-2">
              <input
                value={crTitle}
                onChange={(e) => setCrTitle(e.target.value)}
                placeholder="输入新增变更需求（如：新增涉农普惠子口径）"
                className="flex-1 text-xs border border-slate-200 rounded-md px-2.5 py-1.5"
              />
              <input
                value={crRequester}
                onChange={(e) => setCrRequester(e.target.value)}
                className="w-28 text-xs border border-slate-200 rounded-md px-2 py-1.5"
              />
              <button
                onClick={handleCreateCr}
                className="px-3 py-1.5 rounded-md bg-blue-600 text-white text-xs cursor-pointer"
              >
                提交 CR
              </button>
            </div>
            <div className="space-y-1.5 max-h-52 overflow-y-auto">
              {(crs?.change_requests || []).map((cr: any) => (
                <div key={cr.cr_id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-100 text-xs flex justify-between">
                  <div>
                    <div className="font-semibold text-slate-800">{cr.cr_id} · {cr.title}</div>
                    <div className="text-[11px] text-slate-500">
                      提出方：{cr.requester} · 影响 {cr.impact_tables} 表 · 评估 {cr.est_man_days} 人天
                    </div>
                  </div>
                  <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 text-[10px] h-fit">{cr.status}</span>
                </div>
              ))}
            </div>
          </div>

          {/* v45 Playbook Search */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">v45 · 商业银行一线实施避坑知识库</h2>
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2 top-2" />
                <input
                  value={kbQuery}
                  onChange={(e) => handleSearchKb(e.target.value)}
                  placeholder="检索 1104 / EAST5 / 达梦..."
                  className="text-xs border border-slate-200 rounded-md pl-7 pr-2 py-1 w-48"
                />
              </div>
            </div>
            <div className="space-y-2 max-h-56 overflow-y-auto">
              {kbList.map((k: any) => (
                <div key={k.id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-100 text-xs">
                  <div className="font-semibold text-slate-800">
                    <span className="px-1.5 py-0.5 rounded bg-blue-100 text-blue-700 text-[10px] mr-1.5">{k.tag}</span>
                    {k.title}
                  </div>
                  <div className="text-slate-600 mt-1">{k.solution}</div>
                </div>
              ))}
            </div>
          </div>

          {/* v46 Env Config Diff */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">v46 · DEV / SIT / UAT / PROD 多环境配置漂移</h2>
              <span className="text-xs px-2 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200">
                高危配置 {envDiff?.high_risk_count ?? 0} 项
              </span>
            </div>
            <table className="w-full text-xs">
              <thead className="bg-slate-50 text-slate-500 border-y border-slate-200">
                <tr>
                  <th className="text-left py-1.5 px-2">配置项</th>
                  <th className="text-center py-1.5 px-1">UAT</th>
                  <th className="text-center py-1.5 px-1">PROD</th>
                  <th className="text-center py-1.5 px-2">状态</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(envDiff?.items || []).map((it: any) => (
                  <tr key={it.key} className={it.risk === 'HIGH' ? 'bg-rose-50/60' : ''}>
                    <td className="py-1.5 px-2 font-mono">{it.key}</td>
                    <td className="py-1.5 px-1 text-center font-mono">{it.uat}</td>
                    <td className="py-1.5 px-1 text-center font-mono font-semibold">{it.prod}</td>
                    <td className="py-1.5 px-2 text-center">
                      <span className={`px-1.5 py-0.5 rounded text-[10px] ${it.risk === 'HIGH' ? 'bg-rose-600 text-white' : 'bg-emerald-50 text-emerald-700'}`}>
                        {it.risk}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: SMART PATROL & BENCHMARK (v48-v50) */}
      {tab === 'patrol' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {/* v48 Patrol */}
            <div className="bg-white rounded-xl border border-slate-200 p-4 lg:col-span-2 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-800 flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-blue-600" />
                  v48 · 10 项全链路自动化智能巡检机器人
                </h2>
                <span className="text-sm font-bold text-blue-600">
                  综合健康分：{patrol?.health_score ?? '-'} / 100 ({patrol?.grade ?? '-'}级)
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {(patrol?.checks || []).map((c: any) => (
                  <div key={c.id} className="p-2.5 rounded-lg border border-slate-100 bg-slate-50 text-xs flex items-center justify-between">
                    <div>
                      <div className="font-medium text-slate-800">{c.id} · {c.name}</div>
                      <div className="text-[11px] text-slate-500">{c.detail}</div>
                    </div>
                    {c.status === 'PASS' ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                    ) : (
                      <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0" />
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* v49 Load Benchmark */}
            <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
              <h2 className="text-sm font-semibold text-slate-800 flex items-center gap-1.5">
                <Gauge className="w-4 h-4 text-indigo-600" />
                v49 · 百万级跑批性能压测模拟
              </h2>
              <div className="flex gap-2">
                <select
                  value={targetRows}
                  onChange={(e) => setTargetRows(Number(e.target.value))}
                  className="flex-1 text-xs border border-slate-200 rounded-md px-2 py-1.5"
                >
                  <option value={100000}>10 万笔借据</option>
                  <option value={1000000}>100 万笔借据</option>
                  <option value={5000000}>500 万笔借据</option>
                </select>
                <button
                  onClick={handleRunBenchmark}
                  className="px-3 py-1.5 rounded-md bg-blue-600 text-white text-xs cursor-pointer"
                >
                  执行压测
                </button>
              </div>
              {bench && (
                <div className="space-y-1.5 text-xs bg-slate-50 p-3 rounded-lg border border-slate-100">
                  <div className="flex justify-between"><span className="text-slate-500">预估跑批耗时</span><b className="font-mono text-blue-700">{bench.estimated_batch_seconds} 秒</b></div>
                  <div className="flex justify-between"><span className="text-slate-500">预估内存峰值</span><b className="font-mono">{bench.estimated_memory_mb} MB</b></div>
                  <div className="flex justify-between"><span className="text-slate-500">建议并行分片</span><b className="font-mono">{bench.recommended_parallel_shards} Shards</b></div>
                  <div className="pt-1.5 border-t border-slate-200 text-emerald-700 font-medium">{bench.verdict}</div>
                </div>
              )}
            </div>
          </div>

          {/* v50 Unified Timeline */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2">
            <h2 className="text-sm font-semibold text-slate-800">v50 · 全生命周期统一审计活动时间轴</h2>
            <div className="space-y-1.5 max-h-56 overflow-y-auto">
              {timeline.map((ev: any, i: number) => (
                <div key={ev.id || i} className="flex items-center justify-between text-xs bg-slate-50 px-3 py-1.5 rounded">
                  <span className="font-mono text-slate-400">{ev.timestamp}</span>
                  <span className="font-medium text-slate-700">{ev.actor}</span>
                  <span className="font-mono text-blue-700">{ev.action}</span>
                  <span className="text-slate-600 truncate max-w-xs">{ev.target}</span>
                  <span className="px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 text-[10px]">{ev.status}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
