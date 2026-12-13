import { useEffect, useState } from 'react';
import {
  Activity,
  ShieldAlert,
  Database,
  FileCheck2,
  Presentation,
  RefreshCw,
  FileDown,
  Bell,
  Archive,
  SearchCode,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';
import { apiGet, apiPost } from '../api/client';

type HubTab = 'analytics' | 'governance' | 'operations' | 'executive';

export function RegAnalyticsAndOpsView({ refreshKey }: { refreshKey: number }) {
  const [tab, setTab] = useState<HubTab>('analytics');
  const [loading, setLoading] = useState(false);

  // Train 1 (v13-v17)
  const [largeExp, setLargeExp] = useState<any>(null);
  const [liquidity, setLiquidity] = useState<any>(null);
  const [provision, setProvision] = useState<any>(null);
  const [related, setRelated] = useState<any>(null);
  const [anomalies, setAnomalies] = useState<any>(null);

  // Train 2 (v18-v22)
  const [ddlSql, setDdlSql] = useState(
    "CREATE TABLE ods_corp_loan_ext (\n  loan_id VARCHAR(32) PRIMARY KEY COMMENT '借据号',\n  cust_id VARCHAR(32) NOT NULL COMMENT '客户号',\n  principal_bal DECIMAL(18,2) NOT NULL COMMENT '贷款本金余额',\n  five_class VARCHAR(2) COMMENT '五级分类代码'\n);"
  );
  const [ddlResult, setDdlResult] = useState<any>(null);
  const [profileTable, setProfileTable] = useState('rpt_east5_xdjj');
  const [profileData, setProfileData] = useState<any>(null);
  const [formulas, setFormulas] = useState<any[]>([]);
  const [piiScan, setPiiScan] = useState<any>(null);
  const [dqTrend, setDqTrend] = useState<any>(null);

  // Train 3 (v23-v27)
  const [receiptText, setReceiptText] = useState(
    'EAST-ERR-1002 行业分类码空值 2笔\nG01_205 个人住房贷款环比波动超阈值 1笔\n1104-G14 单一大客户风险暴露超15%监管红线 1笔'
  );
  const [receiptResult, setReceiptResult] = useState<any>(null);
  const [fxData, setFxData] = useState<any>(null);
  const [archives, setArchives] = useState<any[]>([]);
  const [archiveLabel, setArchiveLabel] = useState('2026Q4 正式报送归档');
  const [alertChannel, setAlertChannel] = useState<'feishu' | 'wecom'>('feishu');
  const [alertCard, setAlertCard] = useState<any>(null);
  const [inquiryQ, setInquiryQ] = useState(
    '请说明 2026Q4 1104 G01_205 个人住房贷款环比波动超过 15% 的具体成因及整改措施。'
  );
  const [inquiryPreview, setInquiryPreview] = useState<any>(null);

  // Train 4 (v28-v29)
  const [deck, setDeck] = useState<any>(null);
  const [velocity, setVelocity] = useState<any>(null);

  const loadAnalytics = async () => {
    setLoading(true);
    try {
      const [le, liq, prov, rel, mp] = await Promise.all([
        apiGet('/api/analytics/large-exposures'),
        apiGet('/api/analytics/liquidity-gap'),
        apiGet('/api/analytics/provision-coverage'),
        apiGet('/api/analytics/related-party'),
        apiGet('/api/analytics/multiperiod-anomalies'),
      ]);
      setLargeExp(le);
      setLiquidity(liq);
      setProvision(prov);
      setRelated(rel);
      setAnomalies(mp);
    } finally {
      setLoading(false);
    }
  };

  const loadGovernance = async () => {
    setLoading(true);
    try {
      const [prof, form, pii, tr] = await Promise.all([
        apiGet(`/api/governance/profile/${profileTable}`),
        apiGet<{ formulas: any[] }>('/api/governance/formulas'),
        apiGet('/api/governance/pii-scan'),
        apiGet('/api/governance/dq-trend'),
      ]);
      setProfileData(prof);
      setFormulas(form.formulas || []);
      setPiiScan(pii);
      setDqTrend(tr);
    } finally {
      setLoading(false);
    }
  };

  const loadOperations = async () => {
    setLoading(true);
    try {
      const [fx, arc, card] = await Promise.all([
        apiGet('/api/ops/fx-reconcile'),
        apiGet<{ archives: any[] }>('/api/ops/archives'),
        apiGet(`/api/ops/alert-card?channel=${alertChannel}`),
      ]);
      setFxData(fx);
      setArchives(arc.archives || []);
      setAlertCard(card);
    } finally {
      setLoading(false);
    }
  };

  const loadExecutive = async () => {
    setLoading(true);
    try {
      const [dk, vel] = await Promise.all([
        apiGet('/api/executive/steering-deck'),
        apiGet('/api/executive/team-velocity'),
      ]);
      setDeck(dk);
      setVelocity(vel);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (tab === 'analytics') loadAnalytics();
    else if (tab === 'governance') loadGovernance();
    else if (tab === 'operations') loadOperations();
    else if (tab === 'executive') loadExecutive();
  }, [tab, refreshKey]);

  const handleParseDdl = async () => {
    const res = await apiPost('/api/governance/parse-ddl', { ddl_sql: ddlSql });
    setDdlResult(res);
  };

  const handleProfileChange = async (tbl: string) => {
    setProfileTable(tbl);
    const prof = await apiGet(`/api/governance/profile/${tbl}`);
    setProfileData(prof);
  };

  const handleParseReceipt = async (autoCreate: boolean) => {
    const res = await apiPost('/api/ops/parse-receipt', {
      receipt_text: receiptText,
      auto_create_tickets: autoCreate,
    });
    setReceiptResult(res);
  };

  const handleCreateArchive = async () => {
    await apiPost('/api/ops/archives', { label: archiveLabel });
    const arc = await apiGet<{ archives: any[] }>('/api/ops/archives');
    setArchives(arc.archives || []);
  };

  const handleSwitchChannel = async (ch: 'feishu' | 'wecom') => {
    setAlertChannel(ch);
    const card = await apiGet(`/api/ops/alert-card?channel=${ch}`);
    setAlertCard(card);
  };

  const handleDraftInquiry = async () => {
    const res = await apiPost('/api/ops/inquiry-response', { question: inquiryQ });
    setInquiryPreview(res);
  };

  const handleDownloadInquiryDocx = async () => {
    const resp = await fetch('/api/ops/inquiry-response/export.docx', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: inquiryQ }),
    });
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'RegPilot_监管问询函复函.docx';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="p-6 space-y-5 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900">监管深度分析与报送运营中心</h1>
            <span className="text-xs px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200 font-medium">
              v13.0 — v32.0 银行专家引擎
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            涵盖 1104 大额风险暴露 / 流动性缺口 / IFRS9 拨备 / 关联交易、JR/T 0197 分级分类、监管回执自动建单、多币种折算与高层汇报套件
          </p>
        </div>

        <button
          onClick={() => {
            if (tab === 'analytics') loadAnalytics();
            else if (tab === 'governance') loadGovernance();
            else if (tab === 'operations') loadOperations();
            else loadExecutive();
          }}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700 cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-blue-600' : ''}`} />
          <span>刷新沙箱测算</span>
        </button>
      </div>

      {/* Sub-navigation Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {[
          { id: 'analytics' as HubTab, label: '监管核心指标算法 (v13-v17)', icon: Activity },
          { id: 'governance' as HubTab, label: '数据治理与安全画像 (v18-v22)', icon: Database },
          { id: 'operations' as HubTab, label: '报送运营与监管互动 (v23-v27)', icon: FileCheck2 },
          { id: 'executive' as HubTab, label: '高层汇报与团队效能 (v28-v29)', icon: Presentation },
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

      {/* TAB 1: ANALYTICS (v13-v17) */}
      {tab === 'analytics' && (
        <div className="space-y-4">
          {/* Top KPI strip */}
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">G14 大额暴露超限客户</div>
              <div className="text-2xl font-bold text-rose-600 mt-1">{largeExp?.breach_count ?? '-'}</div>
              <div className="text-[11px] text-slate-400 mt-0.5">一级资本净额红线 15%</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">G21 流动性覆盖率 (LCR)</div>
              <div className="text-2xl font-bold text-emerald-600 mt-1">
                {liquidity?.lcr_pct != null ? `${liquidity.lcr_pct}%` : '-'}
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5">监管下限 ≥ 100%</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">G11 拨备覆盖率 (IFRS9)</div>
              <div className="text-2xl font-bold text-blue-600 mt-1">
                {provision?.provision_coverage_pct != null ? `${provision.provision_coverage_pct}%` : '-'}
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5">不良率 {provision?.npl_ratio_pct ?? '-'}%</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">关联方集团授信总额</div>
              <div className="text-xl font-bold text-slate-800 mt-1">
                {related?.related_group_total != null
                  ? `¥${(related.related_group_total / 10000).toFixed(0)}万`
                  : '-'}
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5">资本占比 {related?.group_capital_ratio_pct ?? '-'}%</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">6期趋势 Z-Score 异动</div>
              <div className="text-2xl font-bold text-amber-600 mt-1">{anomalies?.anomaly_count ?? '-'}</div>
              <div className="text-[11px] text-slate-400 mt-0.5">|Z| &gt; 2.0 触发监管预警</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* v13 Large Exposures */}
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-sm font-semibold text-slate-800 flex items-center gap-1.5">
                  <ShieldAlert className="w-4 h-4 text-rose-500" />
                  v13 · 1104 G14 大额风险暴露集中度监测
                </h2>
                <span className="text-[11px] text-slate-500">
                  一级资本净额: ¥{largeExp?.tier1_capital_net ? (largeExp.tier1_capital_net / 1e8).toFixed(2) : '1.20'}亿
                </span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead className="bg-slate-50 text-slate-500 border-y border-slate-200">
                    <tr>
                      <th className="text-left py-2 px-2">客户编号</th>
                      <th className="text-right py-2 px-2">风险暴露(元)</th>
                      <th className="text-right py-2 px-2">占资本比例</th>
                      <th className="text-center py-2 px-2">合规状态</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(largeExp?.exposures || []).slice(0, 6).map((e: any) => (
                      <tr key={e.cust_id}>
                        <td className="py-2 px-2 font-mono text-slate-700">{e.cust_id}</td>
                        <td className="py-2 px-2 text-right font-mono">{Number(e.exposure_amt).toLocaleString()}</td>
                        <td className="py-2 px-2 text-right font-semibold">{e.ratio_pct}%</td>
                        <td className="py-2 px-2 text-center">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-medium ${
                              e.status === 'BREACH'
                                ? 'bg-rose-50 text-rose-700 border border-rose-200'
                                : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            }`}
                          >
                            {e.status === 'BREACH' ? '超红线' : '合规'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* v14 Liquidity Gap */}
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-sm font-semibold text-slate-800">v14 · 1104 G21 流动性期限缺口与 LCR</h2>
                <span className="text-xs font-semibold text-emerald-600">LCR = {liquidity?.lcr_pct ?? '-'}%</span>
              </div>
              <div className="space-y-2">
                {(liquidity?.buckets || []).map((b: any) => (
                  <div key={b.bucket} className="flex items-center justify-between text-xs bg-slate-50 px-3 py-2 rounded-lg">
                    <span className="font-medium text-slate-700 w-24">{b.bucket}</span>
                    <span className="text-slate-500">流入 ¥{(b.inflow / 10000).toFixed(0)}万</span>
                    <span className="text-slate-500">流出 ¥{(b.outflow / 10000).toFixed(0)}万</span>
                    <span className={`font-mono font-semibold ${b.net_gap >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
                      净缺口 {b.net_gap >= 0 ? '+' : ''}¥{(b.net_gap / 10000).toFixed(0)}万
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* v15 Provision Coverage & v16 Related Party */}
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">v15 · G11 五级分类与 IFRS9 拨备覆盖率测算</h2>
              <div className="space-y-2">
                {(provision?.breakdown || []).map((row: any) => (
                  <div key={row.five_class} className="flex items-center justify-between text-xs border border-slate-100 rounded-lg px-3 py-2">
                    <span className="font-medium text-slate-700">{row.five_class}</span>
                    <span className="text-slate-500">{row.loan_count} 笔</span>
                    <span className="font-mono">余额 ¥{(row.balance / 10000).toFixed(1)}万</span>
                    <span className="font-mono text-blue-700">应计提 ¥{(row.required_provision / 10000).toFixed(1)}万</span>
                  </div>
                ))}
              </div>
            </div>

            {/* v17 Multi-period Z-Score */}
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">v17 · 6期历史趋势 Z-Score 异动监测</h2>
              <div className="space-y-2">
                {(anomalies?.items || []).map((it: any) => (
                  <div key={it.item_code} className="flex items-center justify-between text-xs border border-slate-100 rounded-lg px-3 py-2">
                    <div>
                      <span className="font-mono font-semibold text-slate-800">{it.item_code}</span>
                      <span className="ml-2 text-slate-500">{it.item_name}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono">Z = {it.z_score}</span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-medium ${
                          it.is_anomaly ? 'bg-amber-50 text-amber-700 border border-amber-200' : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {it.is_anomaly ? '异动预警' : '平稳'}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: DATA GOVERNANCE (v18-v22) */}
      {tab === 'governance' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* v18 DDL Reverse Parser */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800 flex items-center gap-1.5">
                <SearchCode className="w-4 h-4 text-blue-600" />
                v18 · SQL DDL 反向解析生成 Mapping 骨架
              </h2>
              <button
                onClick={handleParseDdl}
                className="px-3 py-1 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
              >
                解析 DDL
              </button>
            </div>
            <textarea
              value={ddlSql}
              onChange={(e) => setDdlSql(e.target.value)}
              rows={5}
              className="w-full font-mono text-xs p-2.5 rounded-lg border border-slate-200 bg-slate-50 focus:outline-none focus:border-blue-500"
            />
            {ddlResult && (
              <div className="bg-blue-50/60 border border-blue-200 rounded-lg p-3 text-xs space-y-1.5">
                <div className="font-semibold text-blue-900">
                  解析表：{ddlResult.table_name}（共 {ddlResult.column_count} 列）
                </div>
                {ddlResult.columns.map((c: any) => (
                  <div key={c.name} className="font-mono text-[11px] text-slate-700 flex justify-between">
                    <span>
                      {c.name} ({c.type}) {c.pk ? '🔑PK' : ''}
                    </span>
                    <span className="text-slate-500">{c.suggested_mapping}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* v19 DuckDB Table Data Profiler */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">v19 · DuckDB 表级数据画像剖析</h2>
              <select
                value={profileTable}
                onChange={(e) => handleProfileChange(e.target.value)}
                className="text-xs border border-slate-200 rounded-md px-2 py-1 bg-slate-50"
              >
                <option value="rpt_east5_xdjj">rpt_east5_xdjj (EAST5信贷借据)</option>
                <option value="ods_core_loan">ods_core_loan (核心信贷ODS)</option>
                <option value="rdm_loan_detail">rdm_loan_detail (集市层RDM)</option>
                <option value="rpt_1104_g01">rpt_1104_g01 (1104 G01报表)</option>
              </select>
            </div>
            {profileData && (
              <div className="overflow-x-auto max-h-60 overflow-y-auto">
                <table className="w-full text-xs">
                  <thead className="bg-slate-50 text-slate-500 sticky top-0">
                    <tr>
                      <th className="text-left py-1.5 px-2">字段</th>
                      <th className="text-right py-1.5 px-2">空值数</th>
                      <th className="text-right py-1.5 px-2">空值率</th>
                      <th className="text-right py-1.5 px-2">基数</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(profileData.columns || []).map((c: any) => (
                      <tr key={c.column}>
                        <td className="py-1.5 px-2 font-mono">{c.column}</td>
                        <td className={`py-1.5 px-2 text-right font-mono ${c.null_count > 0 ? 'text-rose-600 font-bold' : ''}`}>
                          {c.null_count}
                        </td>
                        <td className="py-1.5 px-2 text-right">{c.null_rate_pct}%</td>
                        <td className="py-1.5 px-2 text-right font-mono">{c.distinct_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* v21 JR/T 0197 PII Classifier */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">v21 · JR/T 0197 金融数据安全分级分类扫描</h2>
              <span className="text-xs px-2 py-0.5 rounded bg-amber-50 text-amber-700 border border-amber-200">
                识别敏感字段 {piiScan?.sensitive_fields_count ?? 0} 个
              </span>
            </div>
            <div className="max-h-56 overflow-y-auto space-y-1.5">
              {(piiScan?.findings || []).slice(0, 10).map((f: any, idx: number) => (
                <div key={idx} className="flex items-center justify-between text-xs bg-slate-50 px-2.5 py-1.5 rounded">
                  <span className="font-mono text-slate-700">
                    {f.table}.{f.column}
                  </span>
                  <div className="flex items-center gap-2">
                    <span className="text-slate-500">{f.category}</span>
                    <span className="px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 font-semibold text-[10px]">
                      {f.security_level}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* v20 Regulatory Formula Catalog & v22 DQ Trend */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-800">v20 & v22 · 监管标准指标公式库 & 质量得分趋势</h2>
            <div className="flex gap-2 overflow-x-auto pb-1">
              {(dqTrend?.points || []).map((p: any) => (
                <div key={p.period} className="shrink-0 px-3 py-1.5 rounded-lg bg-blue-50 border border-blue-100 text-xs">
                  <div className="text-slate-500 text-[10px]">{p.period}</div>
                  <div className="font-bold text-blue-700">{p.dq_score} 分</div>
                </div>
              ))}
            </div>
            <div className="max-h-40 overflow-y-auto space-y-1.5">
              {formulas.slice(0, 6).map((fm: any) => (
                <div key={fm.code} className="text-xs border border-slate-100 rounded px-2.5 py-1.5">
                  <div className="font-semibold text-slate-800">
                    {fm.code} · {fm.name} <span className="text-blue-600 font-normal">({fm.threshold})</span>
                  </div>
                  <div className="font-mono text-[11px] text-slate-500">{fm.formula}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: OPERATIONS & REGULATOR INTERACTION (v23-v27) */}
      {tab === 'operations' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* v23 Regulator Receipt Parser */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">v23 · 监管校验回执解析 → 自动建单</h2>
              <button
                onClick={() => handleParseReceipt(true)}
                className="px-3 py-1 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
              >
                解析并自动创建缺陷工单
              </button>
            </div>
            <textarea
              value={receiptText}
              onChange={(e) => setReceiptText(e.target.value)}
              rows={3}
              className="w-full font-mono text-xs p-2.5 rounded-lg border border-slate-200 bg-slate-50"
            />
            {receiptResult && (
              <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 text-xs space-y-1">
                <div className="font-semibold text-emerald-800 flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  已解析 {receiptResult.total_errors} 条监管退回错误，自动建单 {receiptResult.created_tickets?.length || 0} 条
                </div>
                {(receiptResult.parsed_errors || []).map((err: any, i: number) => (
                  <div key={i} className="text-slate-700 font-mono text-[11px]">
                    [{err.error_code}] {err.message} (影响 {err.affected_rows} 笔)
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* v24 Multi-Currency FX Reconciler */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">v24 · 多币种外币折人民币 (FX) 核对</h2>
              <span className="text-xs px-2 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200">
                折算差异 {fxData?.diff_count ?? 0} 项
              </span>
            </div>
            <div className="space-y-1.5">
              {(fxData?.items || []).map((it: any) => (
                <div key={it.currency} className="flex items-center justify-between text-xs bg-slate-50 px-3 py-2 rounded-lg">
                  <span className="font-mono font-bold text-slate-800">{it.currency}</span>
                  <span className="text-slate-500">原币 {Number(it.orig_amt).toLocaleString()}</span>
                  <span className="text-slate-500">中间价 {it.pboc_rate}</span>
                  <span className={`font-mono font-semibold ${it.status === 'MISMATCH' ? 'text-rose-600' : 'text-emerald-600'}`}>
                    差异 ¥{Number(it.diff_cny).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* v25 Immutable Submission Archive & v26 Alert Card */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800 flex items-center gap-1.5">
                <Archive className="w-4 h-4 text-blue-600" />
                v25 · 报送历史不可篡改 SHA-256 归档库
              </h2>
              <div className="flex gap-1.5">
                <input
                  value={archiveLabel}
                  onChange={(e) => setArchiveLabel(e.target.value)}
                  className="text-xs border border-slate-200 rounded px-2 py-1 w-36"
                />
                <button
                  onClick={handleCreateArchive}
                  className="px-2.5 py-1 rounded bg-blue-600 text-white text-xs cursor-pointer"
                >
                  生成归档
                </button>
              </div>
            </div>
            <div className="space-y-1.5 max-h-32 overflow-y-auto">
              {archives.length === 0 ? (
                <div className="text-xs text-slate-400 py-3 text-center">暂无归档快照，点击右上角生成 SHA-256 存证</div>
              ) : (
                archives.map((a: any) => (
                  <div key={a.archive_id} className="text-xs bg-slate-50 px-3 py-2 rounded flex justify-between">
                    <span className="font-medium text-slate-700">{a.label}</span>
                    <span className="font-mono text-[10px] text-slate-500">{a.sha256.slice(0, 16)}...</span>
                  </div>
                ))
              )}
            </div>

            <div className="pt-2 border-t border-slate-100">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-semibold text-slate-700 flex items-center gap-1">
                  <Bell className="w-3.5 h-3.5 text-amber-500" />
                  v26 · 飞书 / 企微实时告警卡片负载预览
                </span>
                <div className="flex gap-1">
                  {(['feishu', 'wecom'] as const).map((ch) => (
                    <button
                      key={ch}
                      onClick={() => handleSwitchChannel(ch)}
                      className={`px-2 py-0.5 rounded text-[11px] cursor-pointer ${
                        alertChannel === ch ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {ch === 'feishu' ? '飞书卡片' : '企业微信'}
                    </button>
                  ))}
                </div>
              </div>
              <pre className="text-[10px] bg-slate-900 text-emerald-300 p-2.5 rounded-lg overflow-x-auto max-h-28">
                {JSON.stringify(alertCard?.payload || {}, null, 2)}
              </pre>
            </div>
          </div>

          {/* v27 Regulator Inquiry Letter Responder */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">v27 · 监管问询函智能拟稿 & Word 导出</h2>
              <div className="flex gap-1.5">
                <button
                  onClick={handleDraftInquiry}
                  className="px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs cursor-pointer"
                >
                  生成复函草稿
                </button>
                <button
                  onClick={handleDownloadInquiryDocx}
                  className="flex items-center gap-1 px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white text-xs cursor-pointer"
                >
                  <FileDown className="w-3.5 h-3.5" />
                  <span>导出 .docx</span>
                </button>
              </div>
            </div>
            <textarea
              value={inquiryQ}
              onChange={(e) => setInquiryQ(e.target.value)}
              rows={3}
              className="w-full text-xs p-2.5 rounded-lg border border-slate-200 bg-slate-50"
            />
            {inquiryPreview && (
              <div className="bg-slate-50 border border-slate-200 rounded-lg p-3 text-xs space-y-1.5 max-h-48 overflow-y-auto whitespace-pre-wrap text-slate-700">
                <div className="font-bold text-slate-900">{inquiryPreview.title}</div>
                <div>{inquiryPreview.body}</div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: EXECUTIVE & VELOCITY (v28-v29) */}
      {tab === 'executive' && (
        <div className="space-y-4">
          {/* v29 Team Velocity */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">累计审计留痕动作</div>
              <div className="text-2xl font-bold text-blue-600 mt-1">{velocity?.total_audited_actions ?? 0}</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">工单闭环率</div>
              <div className="text-2xl font-bold text-emerald-600 mt-1">{velocity?.ticket_closure_rate_pct ?? 0}%</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">AI 自动化提效估算</div>
              <div className="text-2xl font-bold text-indigo-600 mt-1">{velocity?.estimated_hours_saved ?? 0} 人时</div>
            </div>
            <div className="bg-white p-4 rounded-xl border border-slate-200">
              <div className="text-xs text-slate-500">项目交付就绪度</div>
              <div className="text-2xl font-bold text-slate-800 mt-1">{deck?.readiness_score ?? '-'} 分</div>
            </div>
          </div>

          {/* v28 8-Slide Executive Steering Deck */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800 flex items-center gap-1.5">
                <Presentation className="w-4 h-4 text-blue-600" />
                v28 · 银行行领导汇报 8 页高层决策大纲 (Executive Steering Deck)
              </h2>
              <span className="text-xs text-slate-500">实时聚合 DuckDB + 工单 + 审计账本</span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
              {(deck?.slides || []).map((sl: any) => (
                <div
                  key={sl.slide_no}
                  className="p-3.5 rounded-xl border border-slate-200 bg-gradient-to-br from-white to-slate-50 flex flex-col justify-between"
                >
                  <div>
                    <div className="text-[10px] font-mono text-blue-600 font-semibold">SLIDE 0{sl.slide_no}</div>
                    <div className="text-xs font-bold text-slate-900 mt-0.5">{sl.title}</div>
                    <ul className="mt-2 space-y-1 text-[11px] text-slate-600 list-disc pl-3.5">
                      {(sl.bullets || []).map((b: string, i: number) => (
                        <li key={i}>{b}</li>
                      ))}
                    </ul>
                  </div>
                  {sl.kpi && (
                    <div className="mt-2.5 pt-2 border-t border-slate-100 text-[11px] font-semibold text-blue-700 flex items-center gap-1">
                      <AlertTriangle className="w-3 h-3 text-blue-500" />
                      <span>{sl.kpi}</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
