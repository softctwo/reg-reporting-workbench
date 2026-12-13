import { useEffect, useState } from 'react';
import {
  MessageSquareCode,
  ShieldCheck,
  GitCompareArrows,
  FolderArchive,
  FileText,
  Sparkles,
  CheckCircle2,
  AlertTriangle,
  FileDown,
  Plus,
  Database,
  Send,
  Upload,
} from 'lucide-react';
import { apiGet, apiPost } from '../api/client';

type PillarTab = 'interview' | 'policy_dq' | 'diff_ledger' | 'assets' | 'docs';

const CAUSE_STYLE: Record<string, string> = {
  HISTORICAL_REPORTING_ERROR: 'bg-sky-50 text-sky-700 border-sky-200',
  ETL_LOGIC_BUG: 'bg-rose-50 text-rose-700 border-rose-200',
  MANUAL_REG_ADJUSTMENT: 'bg-purple-50 text-purple-700 border-purple-200',
  OFF_SYSTEM_LEDGER_GAP: 'bg-amber-50 text-amber-800 border-amber-200',
  TIMING_OR_CUTOFF_DIFF: 'bg-slate-100 text-slate-700 border-slate-200',
};

export function CoreProductivityView({
  refreshKey,
  onRunAgent,
}: {
  refreshKey: number;
  onRunAgent?: (agentId: string, payload?: Record<string, unknown>) => void;
}) {
  const [tab, setTab] = useState<PillarTab>('interview');

  // Pillar 1: Interview -> IT-Mapping
  const [interviewNotes, setInterviewNotes] = useState(
    '借据余额从 ods_core_loan 的 principal_bal 映射到 dkye\n' +
      '国民经济行业分类码大概取自 ods_cust_cif 的 ind_cd，不确定是否已按 GB/T 4754 清洗\n' +
      '欠息金额需要把表内应收利息和表外应收未收利息合计后映射到 qxje\n' +
      '绿色金融子分类标识目前只在绿色金融部手工 Excel 台账中维护，核心系统无字段'
  );
  const [extractRes, setExtractRes] = useState<any>(null);
  const [asrCorrectRes, setAsrCorrectRes] = useState<any>(null);
  const [asrKit, setAsrKit] = useState<any>(null);
  const [customWrong, setCustomWrong] = useState('');
  const [customRight, setCustomRight] = useState('');
  const [customRuleMsg, setCustomRuleMsg] = useState('');
  const [schemaVerifyRes, setSchemaVerifyRes] = useState<any>(null);
  const [crossRegimeRes, setCrossRegimeRes] = useState<any>(null);
  const [versionDiffRes, setVersionDiffRes] = useState<any>(null);
  const [govStrategy, setGovStrategy] = useState<any>(null);
  const [consistencyGate, setConsistencyGate] = useState<any>(null);
  const [branchStatusMap, setBranchStatusMap] = useState<Record<string, any>>({});
  const [branchRemindMap, setBranchRemindMap] = useState<Record<string, string>>({});
  const [generatedEtl, setGeneratedEtl] = useState<any>(null);
  const [etlDialect, setEtlDialect] = useState('GaussDB/PG');
  const [adoptedIds, setAdoptedIds] = useState<Record<string, boolean>>({});
  const [roi, setRoi] = useState<any>(null);
  const [materializeMsg, setMaterializeMsg] = useState('');
  const [remediationMsg, setRemediationMsg] = useState('');
  const [weeklyBrief, setWeeklyBrief] = useState<any>(null);
  const [copiedBrief, setCopiedBrief] = useState(false);
  const [standup, setStandup] = useState<any>(null);
  const [autopilotRes, setAutopilotRes] = useState<any>(null);
  const [autopilotRunning, setAutopilotRunning] = useState(false);
  const [mergeSqlMap, setMergeSqlMap] = useState<Record<string, string>>({});

  // Pillar 2: Policy -> DQ Rules & Governance
  const [policyText, setPolicyText] = useState(
    '1. EAST 5.0 信贷借据表国民经济行业分类码必填且须符合 GB/T 4754 标准；\n' +
      '2. 逾期超过 90 天的贷款五级分类至少归入次级类（不良），不得仍报送正常类；\n' +
      '3. 单户非同业客户大额风险暴露不得超一级资本净额 15%，且余额不得为负；\n' +
      '4. EAST 5.0 欠息金额须同时涵盖表内应收利息与表外应收未收利息。'
  );
  const [dqRes, setDqRes] = useState<any>(null);
  const [dqFixRes, setDqFixRes] = useState<any>(null);
  const [covMatrix, setCovMatrix] = useState<any>(null);
  const [dispatchMsg, setDispatchMsg] = useState('');
  const [readiness, setReadiness] = useState<any>(null);

  // Pillar 3: 5-Way Diff Triage & Manual Ledger Builder
  const [triage, setTriage] = useState<any>(null);
  const [ledgers, setLedgers] = useState<any[]>([]);
  const [newLedgerName, setNewLedgerName] = useState('manual_supp_offbal_guarantee');
  const [newLedgerTitle, setNewLedgerTitle] = useState('表外保函与承兑汇票专项补录台账');
  const [newLedgerDept, setNewLedgerDept] = useState('国际业务部 / 公司金融部');
  const [quickBizKey, setQuickBizKey] = useState('LN20260021');
  const [quickAmt, setQuickAmt] = useState('2400000');

  // Pillar 4: Process Assets
  const [assets, setAssets] = useState<any[]>([]);
  const [assetStats, setAssetStats] = useState<any>(null);
  const [assetQuery, setAssetQuery] = useState('');
  const [harvestMsg, setHarvestMsg] = useState('');
  const [newBankName, setNewBankName] = useState('江南农村商业银行');
  const [newBankType, setNewBankType] = useState('农商行');

  // Pillar 5: Delivery Doc Factory
  const [docTemplates, setDocTemplates] = useState<any[]>([]);
  const [maturity, setMaturity] = useState<any>(null);

  const loadDiffAndLedgers = async () => {
    const [tr, lgs] = await Promise.all([
      apiGet('/api/core-prod/diff/triage'),
      apiGet<{ ledgers: any[] }>('/api/core-prod/ledgers'),
    ]);
    setTriage(tr);
    setLedgers(lgs.ledgers || []);
  };

  const loadAssets = async (q = assetQuery) => {
    const [res, st] = await Promise.all([
      apiGet<{ assets: any[] }>(`/api/core-prod/assets?q=${encodeURIComponent(q)}`),
      apiGet('/api/core-prod/assets/stats'),
    ]);
    setAssets(res.assets || []);
    setAssetStats(st);
  };

  const loadDocs = async () => {
    const [res, mat] = await Promise.all([
      apiGet<{ templates: any[] }>('/api/core-prod/docs/templates'),
      apiGet('/api/core-prod/maturity-radar'),
    ]);
    setDocTemplates(res.templates || []);
    setMaturity(mat);
  };

  useEffect(() => {
    apiGet('/api/core-prod/roi').then(setRoi).catch(() => {});
    apiGet('/api/core-prod/readiness-checklist').then(setReadiness).catch(() => {});
    if (tab === 'policy_dq') {
      apiGet('/api/core-prod/policy/coverage-matrix').then(setCovMatrix).catch(() => {});
      apiGet('/api/core-prod/policy/governance-strategy').then(setGovStrategy).catch(() => {});
    } else if (tab === 'diff_ledger') loadDiffAndLedgers();
    else if (tab === 'assets') loadAssets();
    else if (tab === 'docs') {
      loadDocs();
      apiGet('/api/core-prod/docs/consistency-gate').then(setConsistencyGate).catch(() => {});
    }
  }, [tab, refreshKey]);

  const handleExtractMapping = async () => {
    setSchemaVerifyRes(null);
    const res = await apiPost('/api/core-prod/interview/extract-mapping', {
      interview_notes: interviewNotes,
      target_table: 'rpt_east5_xdjj',
      department: '公司金融部/科技部',
    });
    setExtractRes(res);
  };

  const handleUploadInterviewFile = async (file: File) => {
    setSchemaVerifyRes(null);
    const fd = new FormData();
    fd.append('file', file);
    fd.append('target_table', 'rpt_east5_xdjj');
    fd.append('department', '业务/科技部门');
    const resp = await fetch('/api/core-prod/interview/upload-extract', { method: 'POST', body: fd });
    const data = await resp.json();
    setExtractRes(data);
  };

  const handleImportLedgerXlsx = async (ledgerId: string, file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    const resp = await fetch(`/api/core-prod/ledgers/${ledgerId}/import-xlsx`, { method: 'POST', body: fd });
    const data = await resp.json();
    setMaterializeMsg(`已从 ${file.name} 批量导入 ${data.imported_rows} 条补录记录（台账共 ${data.total_records} 条）！`);
    await loadDiffAndLedgers();
  };

  const handleVerifySchema = async () => {
    if (!extractRes?.mappings) return;
    const res = await apiPost('/api/core-prod/interview/verify-schema', {
      mappings: extractRes.mappings,
    });
    setSchemaVerifyRes(res);
  };

  const handleCheckCrossRegime = async () => {
    if (!extractRes?.mappings) return;
    const res = await apiPost('/api/core-prod/interview/cross-regime-check', {
      mappings: extractRes.mappings,
    });
    setCrossRegimeRes(res);
  };

  const handleVersionDiff = async () => {
    await apiPost('/api/core-prod/interview/snapshot', { label: '当前访谈版本' });
    const diff = await apiGet('/api/core-prod/interview/version-diff');
    setVersionDiffRes(diff);
  };

  const handleValidateApproveLedger = async (ledgerId: string) => {
    const res = await apiPost<any>(`/api/core-prod/ledgers/${ledgerId}/validate-and-approve`, {
      approver: '李媛(行方风控)',
    });
    setMaterializeMsg(
      res.passed
        ? `✓ 台账 ${ledgerId} 已通过防呆质检（核验 ${res.checked_rows} 行）并由 ${res.approved_by} 审批通过！`
        : `✗ 台账 ${ledgerId} 质检驳回：${(res.errors || []).join('；')}`
    );
    await loadDiffAndLedgers();
  };

  const handleParseTranscript = async () => {
    setSchemaVerifyRes(null);
    const res = await apiPost('/api/core-prod/interview/parse-transcript', {
      transcript_text: interviewNotes,
      target_table: 'rpt_east5_xdjj',
    });
    setExtractRes(res);
  };

  const handleAsrCorrect = async () => {
    const res = await apiPost<any>('/api/core-prod/asr/correct', {
      raw_transcript: interviewNotes,
    });
    setAsrCorrectRes(res);
    if (res.corrected_transcript) {
      setInterviewNotes(res.corrected_transcript);
    }
  };

  const handleLoadAsrKit = async () => {
    const [hotwords, loraKit] = await Promise.all([
      apiGet<any>('/api/core-prod/asr/hotwords'),
      apiGet<any>('/api/core-prod/asr/lora-kit'),
    ]);
    setAsrKit({ hotwords, loraKit });
  };

  const handleRunAsrPipeline = async () => {
    const res = await apiPost<any>('/api/core-prod/interview/asr-pipeline', {
      raw_transcript: interviewNotes,
      target_table: 'rpt_east5_xdjj',
    });
    setAsrCorrectRes(res.asr_correction);
    if (res.asr_correction?.corrected_transcript) {
      setInterviewNotes(res.asr_correction.corrected_transcript);
    }
    setExtractRes(res.mapping_extraction);
    setSchemaVerifyRes(res.schema_verification);
  };

  const handleAddCustomAsrRule = async () => {
    if (!customWrong.trim() || !customRight.trim()) return;
    const res = await apiPost<any>('/api/core-prod/asr/rules', {
      wrong: customWrong.trim(),
      right: customRight.trim(),
      reason: '行方专属元数据词典',
    });
    setCustomRuleMsg(`已沉淀本行专属词条：${res.rule.wrong} → ${res.rule.right}（自定义共 ${res.custom_count} 条）`);
    setCustomWrong('');
    setCustomRight('');
  };

  const handleUploadSubtitleFile = async (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('target_table', 'rpt_east5_xdjj');
    const resp = await fetch('/api/core-prod/asr/upload-subtitle', { method: 'POST', body: fd });
    const data = await resp.json();
    setAsrCorrectRes(data.asr_correction);
    if (data.asr_correction?.corrected_transcript) {
      setInterviewNotes(data.asr_correction.corrected_transcript);
    }
    setExtractRes(data.mapping_extraction);
    setSchemaVerifyRes(data.schema_verification);
  };

  const handleRemindPendingBranches = async (ledgerId: string) => {
    const res = await apiPost<any>(`/api/core-prod/ledgers/${ledgerId}/remind-pending`, {});
    setBranchRemindMap((prev) => ({ ...prev, [ledgerId]: res.reminder_text }));
  };

  const handleDispatchBranches = async (ledgerId: string) => {
    const res = await apiPost<any>(`/api/core-prod/ledgers/${ledgerId}/dispatch-branches`, {
      branches: ['总行营业部', '上海分行', '苏州分行', '南京分行'],
      deadline: '2026-12-31 18:00',
    });
    setBranchStatusMap((prev) => ({ ...prev, [ledgerId]: res }));
  };

  const handleGenerateEtlFromInterview = async () => {
    if (!extractRes?.mappings) return;
    const res = await apiPost('/api/core-prod/interview/generate-etl', {
      mappings: extractRes.mappings,
      target_table: extractRes.target_table || 'rpt_east5_xdjj',
      dialect: etlDialect,
    });
    setGeneratedEtl(res);
  };

  const handleDispatchDiffRemediation = async () => {
    const res = await apiPost<any>('/api/core-prod/diff/dispatch-remediation', {});
    setRemediationMsg(
      `已按根因精准分流派发 ${res.dispatched_count} 条整改工单（自动跳过 ${res.skipped_historical_errors} 条历史错报，仅需说明函报备）！`
    );
  };

  const handleLoadWeeklyBrief = async () => {
    const res = await apiGet('/api/core-prod/weekly-brief');
    setWeeklyBrief(res);
  };

  const handleLoadStandup = async () => {
    const res = await apiGet('/api/core-prod/daily-standup');
    setStandup(res);
  };

  const handleRunAutopilot = async () => {
    setAutopilotRunning(true);
    try {
      const res = await apiPost<any>('/api/core-prod/autopilot/run', {});
      setAutopilotRes(res);
      if (res.roi) setRoi(res.roi);
      apiGet('/api/core-prod/readiness-checklist').then(setReadiness).catch(() => {});
      if (tab === 'diff_ledger') await loadDiffAndLedgers();
      else if (tab === 'assets') await loadAssets();
    } finally {
      setAutopilotRunning(false);
    }
  };

  const handleReuseAsset = async (assetId: string) => {
    const res = await apiPost<any>(`/api/core-prod/assets/${assetId}/reuse`, {});
    if (res.roi) setRoi(res.roi);
    setHarvestMsg(`已将资产 ${assetId} 应用至当前项目，累计复用 ${res.asset.reuse_count} 次！`);
    await loadAssets();
  };

  const handleLoadMergeSql = async (ledgerId: string) => {
    const res = await apiGet<{ merge_sql: string }>(`/api/core-prod/ledgers/${ledgerId}/rdm-merge.sql`);
    setMergeSqlMap((prev) => ({ ...prev, [ledgerId]: res.merge_sql }));
  };

  const handleResetLedger = async (ledgerId: string) => {
    await apiPost(`/api/core-prod/ledgers/${ledgerId}/reset`, {});
    setMaterializeMsg(`已清空台账 ${ledgerId} 的测试记录并卸载临时物化表。`);
    await loadDiffAndLedgers();
  };

  const handleMaterializeLedger = async (ledgerId: string) => {
    const res = await apiPost<any>(`/api/core-prod/ledgers/${ledgerId}/materialize`, {});
    setMaterializeMsg(
      res.diff_resolved
        ? `已将台账 ${res.materialized_table}（${res.rows_loaded} 条记录，合计 ¥${Number(res.total_supplement_amt).toLocaleString()}）物化至 DuckDB，DIFF-5W-04 差异已实时归零！`
        : `已物化 ${res.rows_loaded} 条记录，当前剩余差异 ¥${Number(res.remaining_diff).toLocaleString()}`
    );
    await loadDiffAndLedgers();
    apiGet('/api/core-prod/roi').then(setRoi).catch(() => {});
  };

  const handleConfirmDiff = async (diffId: string, code: string) => {
    await apiPost(`/api/core-prod/diff/${diffId}/override`, {
      root_cause_code: code,
      reviewer_note: '行方风控部已在工作台复核确认并留痕归档',
    });
    await loadDiffAndLedgers();
  };

  const handleImportSampleAsset = async () => {
    const res = await apiPost<any>('/api/core-prod/assets/import', {
      assets: [
        {
          category: 'IT_MAPPING',
          title: '城商行 1104 G01/G11 标杆映射模板（跨项目复用包）',
          regime: '1104',
          summary: '包含贷款本金、五级分类、拨备覆盖率及核销贷款剔除标准加工逻辑。',
        },
      ],
    });
    setHarvestMsg(`跨项目资产包导入完成：新增 ${res.imported_new} 项，累加复用次数 ${res.reuse_bumped} 项！`);
    await loadAssets();
  };

  const handleAdopt = async (item: any) => {
    await apiPost('/api/core-prod/interview/adopt-mapping', { item });
    setAdoptedIds((prev) => ({ ...prev, [item.id]: true }));
  };

  const handleCompileDq = async () => {
    setDispatchMsg('');
    const res = await apiPost('/api/core-prod/policy/compile-dq', {
      policy_text: policyText,
      regime: 'EAST 5.0 / 1104',
    });
    setDqRes(res);
  };

  const handleDispatchTickets = async () => {
    if (!dqRes?.rules) return;
    const res = await apiPost<{ dispatched_count: number }>('/api/core-prod/policy/dispatch-governance', {
      rules: dqRes.rules,
    });
    setDispatchMsg(`已自动派发 ${res.dispatched_count} 条监管数据治理工单至多项目缺陷看板！`);
  };

  const handleSuggestDqFix = async () => {
    if (!dqRes?.rules) return;
    const res = await apiPost('/api/core-prod/policy/suggest-fix', { rules: dqRes.rules });
    setDqFixRes(res);
  };

  const handleCreateLedger = async () => {
    if (!newLedgerName.trim() || !newLedgerTitle.trim()) return;
    await apiPost('/api/core-prod/ledgers', {
      table_name: newLedgerName.trim(),
      display_name: newLedgerTitle.trim(),
      owner_dept: newLedgerDept.trim(),
    });
    await loadDiffAndLedgers();
  };

  const handleAddRecord = async (ledgerId: string) => {
    await apiPost(`/api/core-prod/ledgers/${ledgerId}/records`, {
      record: {
        report_date: '2026-12-31',
        loan_id: quickBizKey,
        biz_key: quickBizKey,
        green_sub_cat: 'G44-0302 绿色建筑升级',
        tag_value: '专项补录认定',
        lgfv_flag: 'N',
        supplement_amt: Number(quickAmt) || 0,
        remark: '桌面端在线补录核销差异',
      },
    });
    await loadDiffAndLedgers();
  };

  const handleHarvestAssets = async () => {
    const res = await apiPost<{ harvested_count: number }>('/api/core-prod/assets/harvest', {});
    setHarvestMsg(`已从当前项目自动收集沉淀 ${res.harvested_count} 项可复用过程资产！`);
    await loadAssets();
  };

  const handleBootstrapBank = async () => {
    if (!newBankName.trim()) return;
    const res = await apiPost<any>('/api/core-prod/bootstrap-bank', {
      bank_name: newBankName.trim(),
      bank_type: newBankType,
      regimes: ['1104', 'EAST 5.0', '人行金数'],
    });
    setHarvestMsg(res.message);
    await loadAssets();
    apiGet('/api/core-prod/roi').then(setRoi).catch(() => {});
  };

  return (
    <div className="p-6 space-y-5 max-w-7xl mx-auto">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900">AI 实施五大核心生产力中心</h1>
            <span className="text-xs px-2 py-0.5 rounded-full bg-blue-600 text-white font-medium">
              SDD v84.0 · 156+ API 旗舰里程碑
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            直击银行监管项目五大最耗时环节：访谈高准确度 Mapping 抽取 → 发文规则与数据治理 → 测试差异五维定性与补录台账物化消差 → 过程资产跨项目复用 → AI 交付文档工厂
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleLoadStandup}
            className="px-3 py-2 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 text-xs font-medium cursor-pointer"
          >
            今日驻场站会播报 (v75)
          </button>
          <button
            onClick={handleRunAutopilot}
            disabled={autopilotRunning}
            className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-sm cursor-pointer disabled:opacity-60"
          >
            <Sparkles className="w-4 h-4" />
            <span>{autopilotRunning ? '全链路自治运行中...' : '一键自治跑通五大引擎 (Auto-Pilot)'}</span>
          </button>
        </div>
      </div>

      {standup && (
        <div className="bg-amber-50/70 border border-amber-200 rounded-xl p-4 space-y-2">
          <div className="flex items-center justify-between text-xs font-semibold text-amber-900">
            <span>📋 驻场早会行动清单（{standup.date} · 待闭环核心差异 {standup.unresolved_diffs} 项）</span>
            <button onClick={() => setStandup(null)} className="text-amber-600 hover:text-amber-800 cursor-pointer">收起</button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            {(standup.actions || []).map((a: any, i: number) => (
              <div key={i} className="bg-white rounded-lg p-2.5 border border-amber-100 text-xs flex items-start gap-2">
                <span className={`px-1.5 py-0.5 rounded font-mono text-[10px] font-bold shrink-0 ${a.priority === 'P0' ? 'bg-rose-100 text-rose-700' : 'bg-blue-100 text-blue-700'}`}>
                  {a.priority}
                </span>
                <div>
                  <div className="font-semibold text-slate-800">{a.dept}</div>
                  <div className="text-slate-600 mt-0.5">{a.task}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {autopilotRes && (
        <div className="bg-indigo-50/70 border border-indigo-200 rounded-xl p-4 space-y-2">
          <div className="flex items-center justify-between text-xs font-semibold text-indigo-900">
            <span>✓ Auto-Pilot 五大核心引擎全链路自治演练已完成（{autopilotRes.completed_at}）</span>
            <button onClick={() => setAutopilotRes(null)} className="text-indigo-500 hover:text-indigo-700 cursor-pointer">收起</button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-5 gap-2">
            {(autopilotRes.steps || []).map((st: any) => (
              <div key={st.step} className="bg-white rounded-lg p-2.5 border border-indigo-100 text-[11px]">
                <div className="font-bold text-indigo-700">Step {st.step} · {st.name}</div>
                <div className="text-slate-600 mt-1">{st.summary}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* v67 5-Step Readiness Bar */}
      {readiness && (
        <div className="bg-white px-4 py-3 rounded-xl border border-slate-200 space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold text-slate-800">五大核心环节交付就绪进度</span>
            <span className="font-bold text-blue-600">
              {readiness.completed_steps}/{readiness.total_steps} ({readiness.readiness_pct}%)
            </span>
          </div>
          <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-blue-600 transition-all duration-300"
              style={{ width: `${readiness.readiness_pct}%` }}
            />
          </div>
          <div className="flex flex-wrap gap-2">
            {(readiness.items || []).map((it: any) => (
              <span
                key={it.id}
                className={`text-[11px] px-2 py-0.5 rounded-full border ${
                  it.done ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-slate-50 text-slate-500 border-slate-200'
                }`}
              >
                {it.done ? '✓ ' : '○ '}
                {it.label}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* v61 ROI Banner */}
      {roi && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="bg-white px-4 py-3 rounded-xl border border-slate-200 flex items-center justify-between">
            <div>
              <div className="text-[11px] text-slate-500">AI 累计节省工期</div>
              <div className="text-lg font-bold text-blue-600">{roi.estimated_man_days_saved} 人天</div>
            </div>
            <span className="text-[11px] px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-semibold">{roi.efficiency_multiplier} 提效</span>
          </div>
          <div className="bg-white px-4 py-3 rounded-xl border border-slate-200">
            <div className="text-[11px] text-slate-500">已沉淀可复用过程资产</div>
            <div className="text-lg font-bold text-emerald-600">{roi.reusable_assets_count} 项</div>
          </div>
          <div className="bg-white px-4 py-3 rounded-xl border border-slate-200">
            <div className="text-[11px] text-slate-500">已建设专用补录台账</div>
            <div className="text-lg font-bold text-amber-600">{roi.manual_ledgers_built} 张</div>
          </div>
          <div className="bg-white px-4 py-3 rounded-xl border border-slate-200">
            <div className="text-[11px] text-slate-500">访谈已采纳高置信 Mapping</div>
            <div className="text-lg font-bold text-indigo-600">{roi.adopted_interview_mappings} 字段</div>
          </div>
        </div>
      )}

      {/* 5 Pillar Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {[
          { id: 'interview' as PillarTab, label: '① 访谈→IT-Mapping 抽取', icon: MessageSquareCode },
          { id: 'policy_dq' as PillarTab, label: '② 发文→校验规则与治理', icon: ShieldCheck },
          { id: 'diff_ledger' as PillarTab, label: '③ 差异五维定性 & 补录台账', icon: GitCompareArrows },
          { id: 'assets' as PillarTab, label: '④ 过程资产沉淀复用', icon: FolderArchive },
          { id: 'docs' as PillarTab, label: '⑤ AI 交付文档工厂', icon: FileText },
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

      {/* PILLAR 1: INTERVIEW -> IT-MAPPING */}
      {tab === 'interview' && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-slate-800">粘贴或上传业务/科技部门访谈纪要（AI 自动抽取 IT-Mapping 并评估准确度）</h2>
              <div className="flex items-center gap-2">
                <label className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium cursor-pointer">
                  <Upload className="w-3.5 h-3.5" />
                  <span>上传 .docx/.txt 访谈稿</span>
                  <input
                    type="file"
                    accept=".docx,.txt,.md"
                    className="hidden"
                    onChange={(e) => {
                      const f = e.target.files?.[0];
                      if (f) handleUploadInterviewFile(f);
                    }}
                  />
                </label>
                <label className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-teal-50 hover:bg-teal-100 text-teal-800 border border-teal-200 text-xs font-medium cursor-pointer">
                  <Upload className="w-3.5 h-3.5" />
                  <span>上传 .srt/.vtt 字幕 (v84)</span>
                  <input
                    type="file"
                    accept=".srt,.vtt,.txt"
                    className="hidden"
                    onChange={(e) => {
                      const f = e.target.files?.[0];
                      if (f) handleUploadSubtitleFile(f);
                    }}
                  />
                </label>
                <button
                  onClick={handleRunAsrPipeline}
                  className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium cursor-pointer"
                >
                  一键 ASR纠偏→解析→探活 (v83)
                </button>
                <button
                  onClick={handleAsrCorrect}
                  className="px-3 py-1.5 rounded-lg bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 text-xs font-medium cursor-pointer"
                >
                  ASR 元数据纠偏 (v82)
                </button>
                <button
                  onClick={handleLoadAsrKit}
                  className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium cursor-pointer"
                >
                  热词表 & LoRA 微调套件
                </button>
                <button
                  onClick={handleParseTranscript}
                  className="px-3 py-1.5 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 text-xs font-medium cursor-pointer"
                >
                  按说话人转写稿解析 (v81)
                </button>
                <button
                  onClick={handleExtractMapping}
                  className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>AI 抽取 Mapping & 准确度评分</span>
                </button>
              </div>
            </div>
            <textarea
              value={interviewNotes}
              onChange={(e) => setInterviewNotes(e.target.value)}
              rows={5}
              className="w-full text-xs p-3 rounded-lg border border-slate-200 bg-slate-50 focus:outline-none focus:border-blue-500"
            />
            {asrCorrectRes && (
              <div className="p-3 rounded-lg bg-amber-50/70 border border-amber-200 text-xs space-y-1.5">
                <div className="flex items-center justify-between font-semibold text-amber-900">
                  <span>
                    ✓ 金融元数据 ASR 后纠偏完成：修正 {asrCorrectRes.correction_count} 处音近错听（已自动回填至上方文本框，累计沉淀金标准微调语料 {asrCorrectRes.corpus_total_samples} 条）
                  </span>
                  <button onClick={() => setAsrCorrectRes(null)} className="text-amber-700 hover:text-amber-900 cursor-pointer">
                    收起
                  </button>
                </div>
                {asrCorrectRes.corrections?.length > 0 ? (
                  <div className="flex flex-wrap gap-1.5">
                    {asrCorrectRes.corrections.map((c: any, idx: number) => (
                      <span key={idx} className="px-2 py-0.5 rounded bg-white border border-amber-200 text-[11px] text-slate-700">
                        <span className="line-through text-rose-500">{c.wrong}</span> →{' '}
                        <span className="font-mono font-semibold text-emerald-700">{c.corrected}</span>{' '}
                        <span className="text-slate-400">({c.reason})</span>
                      </span>
                    ))}
                  </div>
                ) : (
                  <div className="text-[11px] text-amber-800">
                    当前文本未命中音近错字（可尝试输入“意思特5.0的贷款余额从欧迪斯考龙的普林西波保映射，按基比四七五四清洗”体验纠偏效果）。
                  </div>
                )}
                <div className="pt-2 border-t border-amber-200/70 flex flex-wrap items-center gap-2">
                  <span className="text-[11px] font-medium text-amber-900">扩充本行专属纠偏词条 (v83)：</span>
                  <input
                    value={customWrong}
                    onChange={(e) => setCustomWrong(e.target.value)}
                    placeholder="ASR错听词（如 西比爱斯）"
                    className="text-[11px] px-2 py-1 rounded border border-amber-200 bg-white w-40"
                  />
                  <span className="text-amber-600">→</span>
                  <input
                    value={customRight}
                    onChange={(e) => setCustomRight(e.target.value)}
                    placeholder="标准表/字段/术语（如 CBS核心）"
                    className="text-[11px] px-2 py-1 rounded border border-amber-200 bg-white w-44"
                  />
                  <button
                    onClick={handleAddCustomAsrRule}
                    className="px-2.5 py-1 rounded bg-amber-600 hover:bg-amber-700 text-white text-[11px] font-medium cursor-pointer"
                  >
                    沉淀词条
                  </button>
                  {customRuleMsg && <span className="text-[11px] text-emerald-700 font-medium">{customRuleMsg}</span>}
                </div>
              </div>
            )}
            {asrKit && (
              <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2 font-semibold text-slate-800">
                  <span>🎙️ 银行监管领域 ASR 三层优化套件（热词 {asrKit.hotwords.total_hotwords} 个 · 金标准样本 {asrKit.loraKit.sample_count} 条）</span>
                  <div className="flex items-center gap-2">
                    <a
                      href="/api/core-prod/asr/rules/export.json"
                      target="_blank"
                      rel="noreferrer"
                      className="px-2.5 py-1 rounded bg-white hover:bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-medium"
                    >
                      导出纠偏词典 JSON
                    </a>
                    <a
                      href="/api/core-prod/asr/lora-kit.zip"
                      className="flex items-center gap-1 px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white text-[11px] font-medium"
                    >
                      <FileDown className="w-3.5 h-3.5" />
                      <span>下载离线 LoRA 微调包 (.zip)</span>
                    </a>
                    <button onClick={() => setAsrKit(null)} className="text-slate-500 hover:text-slate-800 cursor-pointer">
                      收起
                    </button>
                  </div>
                </div>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
                  <div>
                    <div className="text-[11px] font-semibold text-slate-700 mb-1">
                      Layer 1 · Whisper initial_prompt & FunASR hotwords.txt（零GPU即时提准）
                    </div>
                    <pre className="text-[10px] font-mono bg-white border border-slate-200 p-2 rounded max-h-36 overflow-auto whitespace-pre-wrap">
                      {asrKit.hotwords.whisper_initial_prompt + '\n\n--- FunASR hotwords.txt ---\n' + asrKit.hotwords.funasr_hotwords_txt}
                    </pre>
                  </div>
                  <div>
                    <div className="text-[11px] font-semibold text-slate-700 mb-1">
                      Layer 3 · {asrKit.loraKit.base_model} LoRA 微调脚本（{asrKit.loraKit.recommended_hardware}）
                    </div>
                    <pre className="text-[10px] font-mono bg-slate-900 text-emerald-300 p-2 rounded max-h-36 overflow-auto">
                      {asrKit.loraKit.finetune_script_py}
                    </pre>
                  </div>
                </div>
              </div>
            )}
          </div>

          {extractRes && (
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-3">
                <div className="bg-white p-4 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500">抽取字段映射数</div>
                  <div className="text-2xl font-bold text-blue-600 mt-1">{extractRes.extracted_count}</div>
                </div>
                <div className="bg-white p-4 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500">Mapping 准确度评分</div>
                  <div className="text-2xl font-bold text-emerald-600 mt-1">{extractRes.accuracy_score_pct}%</div>
                </div>
                <div className="bg-white p-4 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500">高风险模糊口径（需二次追问）</div>
                  <div className="text-2xl font-bold text-amber-600 mt-1">{extractRes.high_risk_count}</div>
                </div>
              </div>

              <div className="bg-white rounded-xl border border-slate-200 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                  <h3 className="text-sm font-semibold text-slate-800">AI 抽取的 IT-Mapping 草案清单</h3>
                  <div className="flex items-center gap-2">
                    <select
                      value={etlDialect}
                      onChange={(e) => setEtlDialect(e.target.value)}
                      className="text-xs border border-slate-200 rounded-md px-2 py-1 bg-slate-50"
                    >
                      <option value="GaussDB/PG">GaussDB / PG</option>
                      <option value="Oracle/DM8">Oracle / 达梦 DM8</option>
                      <option value="Hive/SparkSQL">Hive / SparkSQL</option>
                      <option value="DuckDB">DuckDB</option>
                    </select>
                    <button
                      onClick={handleGenerateEtlFromInterview}
                      className="px-3 py-1 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
                    >
                      一键直出 ETL SQL (v63)
                    </button>
                    <button
                      onClick={handleVerifySchema}
                      className="px-3 py-1 rounded-md bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 text-xs font-medium cursor-pointer"
                    >
                      物理数仓 Schema 实证探活
                    </button>
                    <button
                      onClick={handleCheckCrossRegime}
                      className="px-3 py-1 rounded-md bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 text-xs font-medium cursor-pointer"
                    >
                      跨制度口径冲突检测
                    </button>
                    <button
                      onClick={handleVersionDiff}
                      className="px-3 py-1 rounded-md bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-medium cursor-pointer"
                    >
                      多轮访谈版本 Diff (v80)
                    </button>
                    <a
                      href="/api/core-prod/interview/export-mapping.xlsx"
                      className="flex items-center gap-1 px-3 py-1 rounded-md bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200 text-xs font-medium"
                    >
                      <FileDown className="w-3.5 h-3.5" />
                      <span>导出评审 Excel</span>
                    </a>
                  </div>
                </div>
                {generatedEtl && (
                  <div className="mb-3 space-y-1">
                    <div className="text-xs font-semibold text-slate-700">
                      已自动编译 {generatedEtl.dialect} 生产级 ETL（{generatedEtl.field_count} 字段）：
                    </div>
                    <pre className="text-[11px] font-mono bg-slate-900 text-emerald-300 p-3 rounded-lg overflow-x-auto">
                      {generatedEtl.etl_sql}
                    </pre>
                  </div>
                )}
                {schemaVerifyRes && (
                  <div className="mb-3 p-2.5 rounded-lg bg-indigo-50/70 border border-indigo-200 text-xs text-indigo-900">
                    物理 Schema 实证完成：共核验 {schemaVerifyRes.total_checked} 项，数仓实证存在 {schemaVerifyRes.verified_in_db} 项（实证准确度 {schemaVerifyRes.empirical_accuracy_pct}%）。
                  </div>
                )}
                {crossRegimeRes && crossRegimeRes.conflicts?.length > 0 && (
                  <div className="mb-3 p-3 rounded-lg bg-amber-50/70 border border-amber-200 space-y-1.5 text-xs">
                    <div className="font-semibold text-amber-900">
                      跨制度 Mapping 口径冲突预警（检出 {crossRegimeRes.conflict_count} 项潜在表间不平风险）：
                    </div>
                    {crossRegimeRes.conflicts.map((cf: any, i: number) => (
                      <div key={i} className="bg-white/80 p-2 rounded border border-amber-200 text-slate-700">
                        <b>[{cf.target_field} · {cf.regimes}]</b> {cf.conflict} → <span className="text-blue-700">{cf.fix}</span>
                      </div>
                    ))}
                  </div>
                )}
                {versionDiffRes && (
                  <div className="mb-3 p-3 rounded-lg bg-slate-50 border border-slate-200 space-y-1 text-xs">
                    <div className="font-semibold text-slate-800">
                      多轮访谈口径 Diff（{versionDiffRes.base_version} → {versionDiffRes.target_version} · 准确度变化 {versionDiffRes.accuracy_delta_pct >= 0 ? '+' : ''}{versionDiffRes.accuracy_delta_pct}% · 变更 {versionDiffRes.change_count} 项）：
                    </div>
                    {(versionDiffRes.changes || []).map((ch: any, i: number) => (
                      <div key={i} className="font-mono text-[11px] text-slate-700">
                        [{ch.change_type}] {ch.field}: {ch.before || '无'} → {ch.after || '删除'}
                      </div>
                    ))}
                  </div>
                )}
                <table className="w-full text-xs">
                  <thead className="bg-slate-50 text-slate-500 border-y border-slate-200">
                    <tr>
                      <th className="text-left py-2 px-2">目标字段</th>
                      <th className="text-left py-2 px-2">源表.源字段</th>
                      <th className="text-left py-2 px-2">加工逻辑</th>
                      <th className="text-center py-2 px-2">置信度</th>
                      <th className="text-center py-2 px-2">操作</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(extractRes.mappings || []).map((m: any) => (
                      <tr key={m.id}>
                        <td className="py-2 px-2 font-mono font-semibold text-slate-800">{m.target_field}</td>
                        <td className="py-2 px-2 font-mono text-blue-700">{m.source_table}.{m.source_field}</td>
                        <td className="py-2 px-2 text-slate-600">{m.transform_rule}</td>
                        <td className="py-2 px-2 text-center">
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${m.risk_level === 'HIGH' ? 'bg-amber-50 text-amber-700 border border-amber-200' : 'bg-emerald-50 text-emerald-700 border border-emerald-200'}`}>
                            {m.confidence_pct}%
                          </span>
                        </td>
                        <td className="py-2 px-2 text-center">
                          <button
                            onClick={() => handleAdopt(m)}
                            disabled={adoptedIds[m.id]}
                            className={`px-2.5 py-1 rounded text-[11px] cursor-pointer ${adoptedIds[m.id] ? 'bg-emerald-100 text-emerald-700' : 'bg-blue-600 text-white hover:bg-blue-700'}`}
                          >
                            {adoptedIds[m.id] ? '已采纳' : '采纳入库'}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {extractRes.clarification_questions?.length > 0 && (
                <div className="bg-amber-50/70 rounded-xl border border-amber-200 p-4 space-y-2">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-amber-900 flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4 text-amber-600" />
                      自动生成的《二次业务澄清追问清单》（提升 Mapping 准确度至 95%+）
                    </h3>
                    <a
                      href="/api/core-prod/interview/clarification-list.docx"
                      className="flex items-center gap-1 px-2.5 py-1 rounded bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium"
                    >
                      <FileDown className="w-3.5 h-3.5" />
                      <span>导出澄清确认单 .docx</span>
                    </a>
                  </div>
                  {extractRes.clarification_questions.map((q: any, i: number) => (
                    <div key={i} className="text-xs text-amber-900 bg-white/80 p-2.5 rounded-lg border border-amber-200">
                      <b>[{q.field}]</b> {q.question}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* PILLAR 2: POLICY -> DQ RULES & GOVERNANCE */}
      {tab === 'policy_dq' && (
        <div className="space-y-4">
          {covMatrix && (
            <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-800">
                  六大商业银行监管制度自动化规则覆盖率（总规则 {covMatrix.total_rules} 条 · 自动化率 {covMatrix.automation_coverage_pct}%）
                </span>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-2">
                {(covMatrix.regimes || []).map((rg: any) => (
                  <div key={rg.regime} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                    <div className="font-semibold text-slate-800 truncate">{rg.regime}</div>
                    <div className="text-lg font-bold text-blue-600 mt-0.5">{rg.pass_rate_pct}%</div>
                    <div className="text-[10px] text-slate-500">规则 {rg.automated}/{rg.total_rules} · 高危 {rg.high_issues}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
          {govStrategy && (
            <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2.5">
              <div className="text-xs font-semibold text-slate-800">
                v80 · 监管数据治理「源头治本 vs 集市治标 vs 业务补录」决策矩阵（预计总投入 {govStrategy.total_est_man_days} 人天）
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
                {(govStrategy.items || []).map((it: any, idx: number) => (
                  <div key={idx} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-1">
                    <div className="font-semibold text-slate-900">{it.issue_type}</div>
                    <div className="text-blue-700 font-medium">{it.strategy_label} · {it.est_days} 人天</div>
                    <div className="text-slate-600 text-[11px]">{it.recommendation}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">输入监管发文条款（AI 自动编译 DuckDB SQL 检核规则并触发监管数据治理）</h2>
              <button
                onClick={handleCompileDq}
                className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>编译规则并立即沙箱跑批</span>
              </button>
            </div>
            <textarea
              value={policyText}
              onChange={(e) => setPolicyText(e.target.value)}
              rows={4}
              className="w-full text-xs p-3 rounded-lg border border-slate-200 bg-slate-50"
            />
          </div>

          {dqRes && (
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="text-sm font-semibold text-slate-800">
                  已编译执行 {dqRes.compiled_rule_count} 条规则 · 检出 <span className="text-rose-600">{dqRes.total_governance_issues}</span> 笔监管数据治理问题
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={handleSuggestDqFix}
                    className="px-3 py-1.5 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 text-xs font-medium cursor-pointer"
                  >
                    AI 生成修复 SQL (v67)
                  </button>
                  <a
                    href="/api/core-prod/policy/export-rules.sql"
                    className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium"
                  >
                    <FileDown className="w-3.5 h-3.5" />
                    <span>导出检核规则 .sql</span>
                  </a>
                  <button
                    onClick={handleDispatchTickets}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium cursor-pointer"
                  >
                    <Send className="w-3.5 h-3.5" />
                    <span>一键派发数据治理工单</span>
                  </button>
                </div>
              </div>
              {dispatchMsg && (
                <div className="text-xs bg-emerald-50 text-emerald-800 border border-emerald-200 px-3 py-2 rounded-lg flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                  <span>{dispatchMsg}</span>
                </div>
              )}
              {dqFixRes && dqFixRes.suggestions?.length > 0 && (
                <div className="bg-indigo-50/70 border border-indigo-200 rounded-lg p-3 space-y-2 text-xs">
                  <div className="font-semibold text-indigo-900">AI 自动生成的监管数据治理修复 SQL 建议：</div>
                  {dqFixRes.suggestions.map((s: any) => (
                    <div key={s.rule_id} className="space-y-1">
                      <div className="font-medium text-slate-800">{s.rule_id} · {s.title}（{s.issue_count} 笔）</div>
                      <pre className="text-[11px] font-mono bg-slate-900 text-sky-300 p-2 rounded overflow-x-auto">{s.fix_sql}</pre>
                    </div>
                  ))}
                </div>
              )}
              <div className="space-y-2.5">
                {(dqRes.rules || []).map((r: any) => (
                  <div key={r.rule_id} className="p-3 rounded-lg border border-slate-200 bg-slate-50 space-y-1.5 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900">{r.rule_id} · {r.title}</span>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${r.issue_count > 0 ? 'bg-rose-100 text-rose-700' : 'bg-emerald-100 text-emerald-700'}`}>
                        {r.issue_count > 0 ? `检出 ${r.issue_count} 笔问题` : '全部合规'}
                      </span>
                    </div>
                    <div className="text-slate-600">治理路径：<b>{r.governance_path}</b> · 责任部门：{r.owner_dept}</div>
                    <pre className="text-[11px] font-mono bg-slate-900 text-emerald-300 p-2 rounded overflow-x-auto">{r.sql}</pre>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* PILLAR 3: 5-WAY DIFF TRIAGE & MANUAL LEDGER BUILDER */}
      {tab === 'diff_ledger' && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-slate-800">
                数据测试差异五维智能定性（区分：历史报错 / 加工逻辑错 / 人为考核调表 / 线下手工台账缺失 / 时点差异）
              </h2>
              <div className="flex items-center gap-2">
                {onRunAgent && (
                  <button
                    onClick={() => onRunAgent('07_root_cause_attributor', { issue_key: 'LN20260009' })}
                    className="px-3 py-1.5 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 text-xs font-medium cursor-pointer"
                  >
                    唤起 Agent 07 实时归因穿透
                  </button>
                )}
                <button
                  onClick={handleDispatchDiffRemediation}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium cursor-pointer"
                >
                  <Send className="w-3.5 h-3.5" />
                  <span>按根因智能分流派单 (v63)</span>
                </button>
                <a
                  href="/api/core-prod/diff/explanation-letter.docx"
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium"
                >
                  <FileDown className="w-3.5 h-3.5" />
                  <span>导出监管局正式说明函 (.docx)</span>
                </a>
              </div>
            </div>
            {remediationMsg && (
              <div className="text-xs bg-emerald-50 text-emerald-800 border border-emerald-200 px-3 py-2 rounded-lg">
                {remediationMsg}
              </div>
            )}
            <div className="space-y-2.5">
              {(triage?.cases || []).map((c: any) => (
                <div key={c.diff_id} className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/70 space-y-1.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-semibold text-slate-900">
                      {c.diff_id} · {c.report} <span className="font-mono text-slate-500">({c.metric_or_key})</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-semibold text-slate-700">差异额：¥{Number(c.diff_amt).toLocaleString()}</span>
                      <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${CAUSE_STYLE[c.root_cause_code] || 'bg-slate-100'}`}>
                        {c.root_cause_label}
                      </span>
                    </div>
                  </div>
                  <div className="text-slate-600"><b>AI 证据：</b>{c.ai_evidence}</div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="text-blue-700"><b>处置路径：</b>{c.recommended_action}</div>
                    <button
                      onClick={() => handleConfirmDiff(c.diff_id, c.root_cause_code)}
                      className="px-2.5 py-1 rounded bg-white hover:bg-slate-100 border border-slate-200 text-[11px] text-slate-700 cursor-pointer"
                    >
                      {c.reviewer_note ? '✓ 行方已复核留痕' : '行方复核确认'}
                    </button>
                  </div>
                  {c.reviewer_note && (
                    <div className="text-[11px] text-emerald-700 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded">
                      复核意见：{c.reviewer_note}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Dedicated Manual Ledger Builder */}
          <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-slate-800 flex items-center gap-1.5">
                <Database className="w-4 h-4 text-amber-600" />
                专用补录台账系统构建器（解决线下手工台账数据缺失问题）
              </h2>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-2 bg-slate-50 p-3 rounded-lg border border-slate-200">
              <input
                value={newLedgerName}
                onChange={(e) => setNewLedgerName(e.target.value)}
                placeholder="补录表英文名"
                className="text-xs border border-slate-200 rounded px-2.5 py-1.5 bg-white font-mono"
              />
              <input
                value={newLedgerTitle}
                onChange={(e) => setNewLedgerTitle(e.target.value)}
                placeholder="补录台账中文名称"
                className="text-xs border border-slate-200 rounded px-2.5 py-1.5 bg-white"
              />
              <input
                value={newLedgerDept}
                onChange={(e) => setNewLedgerDept(e.target.value)}
                placeholder="补录责任部门"
                className="text-xs border border-slate-200 rounded px-2.5 py-1.5 bg-white"
              />
              <button
                onClick={handleCreateLedger}
                className="flex items-center justify-center gap-1 px-3 py-1.5 rounded bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>一键生成专用补录表 & DDL</span>
              </button>
            </div>

            <div className="space-y-3">
              {ledgers.map((lg: any) => (
                <div key={lg.ledger_id} className="p-3.5 rounded-xl border border-slate-200 space-y-2.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="font-bold text-slate-900">{lg.ledger_id} · {lg.display_name}</span>
                      <span className="ml-2 font-mono text-blue-600">{lg.table_name}</span>
                      <span className="ml-2 text-slate-400">({lg.owner_dept})</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleDispatchBranches(lg.ledger_id)}
                        className="px-2.5 py-1 rounded bg-sky-50 hover:bg-sky-100 text-sky-700 border border-sky-200 font-medium cursor-pointer"
                      >
                        下发分行填报任务 (v81)
                      </button>
                      <button
                        onClick={() => handleValidateApproveLedger(lg.ledger_id)}
                        className="px-2.5 py-1 rounded bg-purple-50 hover:bg-purple-100 text-purple-700 border border-purple-200 font-medium cursor-pointer"
                      >
                        {lg.approval_status === 'APPROVED' ? '✓ 风控已复核通过' : '防呆质检与风控签批 (v80)'}
                      </button>
                      <button
                        onClick={() => handleMaterializeLedger(lg.ledger_id)}
                        className="px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white font-medium cursor-pointer"
                      >
                        物化入库并实时复测消差
                      </button>
                      <button
                        onClick={() => handleLoadMergeSql(lg.ledger_id)}
                        className="px-2.5 py-1 rounded bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 font-medium cursor-pointer"
                      >
                        生成 RDM 回流融合 SQL (v65)
                      </button>
                      <a
                        href={`/api/core-prod/ledgers/${lg.ledger_id}/template.xlsx`}
                        className="flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200 font-medium"
                      >
                        <FileDown className="w-3.5 h-3.5" />
                        <span>下载 Excel 补录模板</span>
                      </a>
                      <label className="flex items-center gap-1 px-2.5 py-1 rounded bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 font-medium cursor-pointer">
                        <Upload className="w-3.5 h-3.5" />
                        <span>导入 Excel 补录</span>
                        <input
                          type="file"
                          accept=".xlsx"
                          className="hidden"
                          onChange={(e) => {
                            const f = e.target.files?.[0];
                            if (f) handleImportLedgerXlsx(lg.ledger_id, f);
                          }}
                        />
                      </label>
                    </div>
                  </div>
                  {materializeMsg && lg.ledger_id === 'LDG-001' && (
                    <div className="text-xs bg-emerald-50 text-emerald-800 border border-emerald-200 px-3 py-2 rounded-lg">
                      {materializeMsg}
                    </div>
                  )}
                  <pre className="text-[11px] font-mono bg-slate-900 text-emerald-300 p-2.5 rounded-lg overflow-x-auto">
                    {lg.ddl_sql}
                  </pre>
                  {mergeSqlMap[lg.ledger_id] && (
                    <div className="space-y-1">
                      <div className="text-[11px] font-semibold text-indigo-700">RDM 集市幂等去重融合 SQL：</div>
                      <pre className="text-[11px] font-mono bg-slate-900 text-sky-300 p-2.5 rounded-lg overflow-x-auto">
                        {mergeSqlMap[lg.ledger_id]}
                      </pre>
                    </div>
                  )}
                  {branchStatusMap[lg.ledger_id] && (
                    <div className="p-3 rounded-lg bg-sky-50/70 border border-sky-200 space-y-1.5">
                      <div className="font-semibold text-sky-900 flex flex-wrap items-center justify-between gap-2">
                        <span>分行外发填报进度（已完成 {branchStatusMap[lg.ledger_id].submitted_branches}/{branchStatusMap[lg.ledger_id].total_branches} · {branchStatusMap[lg.ledger_id].completion_pct}%）</span>
                        <div className="flex items-center gap-2">
                          <span className="font-mono">已汇总 ¥{Number(branchStatusMap[lg.ledger_id].total_submitted_amt).toLocaleString()}</span>
                          <button
                            onClick={() => handleRemindPendingBranches(lg.ledger_id)}
                            className="px-2 py-0.5 rounded bg-amber-600 hover:bg-amber-700 text-white text-[11px] font-medium cursor-pointer"
                          >
                            一键催办未提交分行 (v84)
                          </button>
                          <a
                            href={`/api/core-prod/ledgers/${lg.ledger_id}/summary-report.docx`}
                            className="px-2 py-0.5 rounded bg-white hover:bg-sky-100 text-sky-800 border border-sky-200 text-[11px] font-medium"
                          >
                            导出分行汇总报告 .docx
                          </a>
                        </div>
                      </div>
                      {branchRemindMap[lg.ledger_id] && (
                        <pre className="text-[11px] whitespace-pre-wrap bg-amber-50 border border-amber-200 text-amber-900 p-2 rounded">
                          {branchRemindMap[lg.ledger_id]}
                        </pre>
                      )}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-1.5">
                        {(branchStatusMap[lg.ledger_id].tasks || []).map((t: any) => (
                          <div key={t.branch} className="bg-white px-2.5 py-1.5 rounded border border-sky-100 flex justify-between text-[11px]">
                            <span><b>{t.branch}</b> · <span className="font-mono text-slate-400">{t.token}</span></span>
                            <span className={t.status === 'SUBMITTED' ? 'text-emerald-700 font-semibold' : 'text-amber-600'}>{t.status}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    <span className="text-slate-500">在线补录一条测试记录：</span>
                    <input
                      value={quickBizKey}
                      onChange={(e) => setQuickBizKey(e.target.value)}
                      className="text-xs border border-slate-200 rounded px-2 py-1 w-28 font-mono"
                    />
                    <input
                      value={quickAmt}
                      onChange={(e) => setQuickAmt(e.target.value)}
                      className="text-xs border border-slate-200 rounded px-2 py-1 w-28 font-mono"
                    />
                    <button
                      onClick={() => handleAddRecord(lg.ledger_id)}
                      className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-900 text-white text-xs cursor-pointer"
                    >
                      写入补录台账 (当前 {lg.records?.length || 0} 条)
                    </button>
                    <button
                      onClick={() => handleResetLedger(lg.ledger_id)}
                      className="px-2.5 py-1 rounded bg-white hover:bg-rose-50 text-rose-600 border border-rose-200 text-xs cursor-pointer"
                    >
                      重置台账测试数据
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* PILLAR 4: PROCESS ASSET REUSE HUB */}
      {tab === 'assets' && (
        <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-slate-800">项目过程资产沉淀与跨项目复用中心</h2>
            <div className="flex items-center gap-2">
              <input
                value={assetQuery}
                onChange={(e) => {
                  setAssetQuery(e.target.value);
                  loadAssets(e.target.value);
                }}
                placeholder="检索 Mapping / 规则 / 补录表..."
                className="text-xs border border-slate-200 rounded-md px-2.5 py-1.5 w-48"
              />
              <button
                onClick={handleHarvestAssets}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>一键沉淀本项目过程资产</span>
              </button>
              <button
                onClick={handleImportSampleAsset}
                className="px-2.5 py-1.5 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 text-xs font-medium cursor-pointer"
              >
                导入跨项目资产包
              </button>
              <a
                href="/api/core-prod/assets/handbook.md"
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-900 text-white text-xs font-medium"
              >
                导出复用手册 (.md)
              </a>
              <a
                href="/api/core-prod/assets/export.json"
                target="_blank"
                rel="noreferrer"
                className="px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium"
              >
                导出 JSON 资产包
              </a>
            </div>
          </div>
          {/* v79 New Bank Bootstrapper */}
          <div className="p-3.5 rounded-xl bg-indigo-50/60 border border-indigo-200 flex flex-wrap items-center gap-2 text-xs">
            <span className="font-semibold text-indigo-900">🚀 新银行冷启动向导 (v79)：</span>
            <input
              value={newBankName}
              onChange={(e) => setNewBankName(e.target.value)}
              placeholder="输入新银行名称"
              className="border border-indigo-200 rounded-md px-2.5 py-1 bg-white w-44"
            />
            <select
              value={newBankType}
              onChange={(e) => setNewBankType(e.target.value)}
              className="border border-indigo-200 rounded-md px-2 py-1 bg-white"
            >
              <option value="城商行">城商行</option>
              <option value="农商行">农商行</option>
              <option value="股份制银行">股份制银行</option>
            </select>
            <button
              onClick={handleBootstrapBank}
              className="px-3 py-1 rounded-md bg-indigo-600 hover:bg-indigo-700 text-white font-medium cursor-pointer"
            >
              一键复用资产并冷启动新项目
            </button>
          </div>
          {harvestMsg && (
            <div className="text-xs bg-emerald-50 text-emerald-800 border border-emerald-200 px-3 py-2 rounded-lg">
              {harvestMsg}
            </div>
          )}
          {assetStats && (
            <div className="flex flex-wrap items-center gap-3 text-xs bg-blue-50/60 border border-blue-100 px-3.5 py-2 rounded-lg text-blue-900">
              <span>资产总数：<b>{assetStats.total_assets}</b></span>
              <span>累计跨项目复用：<b>{assetStats.total_reuse_hits} 次</b></span>
              {Object.entries(assetStats.by_category || {}).map(([k, v]) => (
                <span key={k} className="px-2 py-0.5 rounded bg-white border border-blue-200 font-mono text-[10px]">
                  {k}: {String(v)}
                </span>
              ))}
            </div>
          )}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {assets.map((a: any) => (
              <div key={a.asset_id} className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/70 space-y-1.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-700 font-mono text-[10px] font-semibold">
                    {a.category}
                  </span>
                  <span className="text-[11px] text-slate-400">已复用 {a.reuse_count} 个项目 · {a.created_at}</span>
                </div>
                <div className="font-semibold text-slate-900">{a.title}</div>
                <div className="text-slate-600">{a.summary}</div>
                <div className="pt-1 flex justify-end">
                  <button
                    onClick={() => handleReuseAsset(a.asset_id)}
                    className="px-2.5 py-1 rounded bg-white hover:bg-blue-50 text-blue-700 border border-blue-200 text-[11px] font-medium cursor-pointer"
                  >
                    应用到当前项目 (+1 复用)
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* PILLAR 5: AI DELIVERY DOCUMENT FACTORY */}
      {tab === 'docs' && (
        <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-slate-800">AI 项目交付文档一键编撰工厂（6 大核心 Word 交付物）</h2>
              <p className="text-xs text-slate-500 mt-0.5">
                自动提取沙箱中最新的访谈 Mapping、发文治理结果、五维差异定性与补录台账 DDL，直接生成标准 `.docx` 交付文档。
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={handleLoadWeeklyBrief}
                className="px-3 py-2 rounded-lg bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200 text-xs font-medium cursor-pointer"
              >
                生成一页纸周报速报
              </button>
              <a
                href="/api/core-prod/audit-qa-handbook.docx"
                className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-purple-600 hover:bg-purple-700 text-white text-xs font-medium"
              >
                <FileDown className="w-3.5 h-3.5" />
                <span>监管迎检 Q&A 手册 (.docx)</span>
              </a>
              <a
                href="/api/core-prod/go-live-dossier.docx"
                className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium"
              >
                <FileDown className="w-3.5 h-3.5" />
                <span>投产上线总评档案 (.docx)</span>
              </a>
              <a
                href="/api/core-prod/executive-report.md"
                className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-900 text-white text-xs font-medium"
              >
                导出知识库白皮书 (.md)
              </a>
              <a
                href="/api/core-prod/snapshot/export.json"
                target="_blank"
                rel="noreferrer"
                className="px-3 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-medium"
              >
                导出项目快照 (.json)
              </a>
              <a
                href="/api/core-prod/excel-pack.zip"
                className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium"
              >
                <FileDown className="w-3.5 h-3.5" />
                <span>全套 Excel 底稿打包 (.zip)</span>
              </a>
              <a
                href="/api/core-prod/ultimate-delivery-pack.zip"
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-blue-700 hover:bg-blue-800 text-white text-xs font-semibold shadow-sm"
              >
                <FileDown className="w-3.5 h-3.5" />
                <span>终极 19 件套交付大礼包 (.zip)</span>
              </a>
              <a
                href="/api/core-prod/docs/bundle.zip"
                className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium shadow-2xs"
              >
                <FileDown className="w-3.5 h-3.5" />
                <span>6 合 1 全部交付文档一键打包 (.zip)</span>
              </a>
            </div>
          </div>
          {consistencyGate && (
            <div className="p-3 rounded-xl bg-emerald-50/70 border border-emerald-200 text-xs space-y-1.5">
              <div className="font-semibold text-emerald-900 flex items-center justify-between">
                <span>✓ v80 19件套出厂前跨文档一致性终审门禁：{consistencyGate.gate_status}</span>
                <span className="text-[11px] text-emerald-700">核验 {consistencyGate.checked_count} 项全绿</span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-1.5">
                {(consistencyGate.checks || []).map((ck: any, i: number) => (
                  <div key={i} className="bg-white/80 px-2.5 py-1.5 rounded border border-emerald-200 flex justify-between">
                    <span className="text-slate-700">{ck.check}</span>
                    <span className="font-mono font-semibold text-emerald-700">{ck.left} == {ck.right}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
          {weeklyBrief && (
            <div className="space-y-1.5">
              <div className="flex justify-end">
                <button
                  onClick={() => {
                    navigator.clipboard?.writeText(weeklyBrief.markdown || '');
                    setCopiedBrief(true);
                    setTimeout(() => setCopiedBrief(false), 2000);
                  }}
                  className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-900 text-white text-[11px] cursor-pointer"
                >
                  {copiedBrief ? '✓ 已复制 Markdown 到剪贴板' : '一键复制发飞书/企微群'}
                </button>
              </div>
              <pre className="text-xs bg-slate-50 border border-slate-200 rounded-xl p-3.5 whitespace-pre-wrap text-slate-700 font-sans">
                {weeklyBrief.markdown}
              </pre>
            </div>
          )}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {docTemplates.map((tpl: any) => (
              <div key={tpl.doc_type} className="p-4 rounded-xl border border-slate-200 bg-gradient-to-br from-white to-slate-50 flex flex-col justify-between gap-3">
                <div>
                  <span className="text-[10px] px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 font-medium">
                    {tpl.phase}
                  </span>
                  <div className="text-sm font-bold text-slate-900 mt-2">{tpl.title}</div>
                </div>
                <a
                  href={`/api/core-prod/docs/${tpl.doc_type}/export.docx`}
                  className="flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium transition"
                >
                  <FileDown className="w-3.5 h-3.5" />
                  <span>一键生成并下载 .docx</span>
                </a>
              </div>
            ))}
          </div>
          {maturity && (
            <div className="mt-4 pt-4 border-t border-slate-100 space-y-2.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-800">v76 · 六维项目交付成熟度评估</span>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold">
                  {maturity.overall_score} 分 · {maturity.maturity_level}
                </span>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-2">
                {(maturity.dimensions || []).map((d: any) => (
                  <div key={d.dimension} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                    <div className="text-slate-500 text-[11px]">{d.dimension}</div>
                    <div className="text-base font-bold text-blue-600 mt-0.5">{d.score}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
