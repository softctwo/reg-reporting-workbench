import { useState } from 'react';
import { ShieldCheck, FileSpreadsheet, CheckCircle2, Award, Radio } from 'lucide-react';
import { apiGet, apiPost } from '../../api/client';

export function V3WorkbenchPanels() {
  // v123: Dual CSV Reconcile UI
  const [baseFile, setBaseFile] = useState<File | null>(null);
  const [currFile, setCurrFile] = useState<File | null>(null);
  const [keyCol, setKeyCol] = useState('loan_id');
  const [amtCol, setAmtCol] = useState('dkye');
  const [csvRes, setCsvRes] = useState<any>(null);

  // v124: Interactive ASR Corpus Verification Studio
  const [corpusSamples, setCorpusSamples] = useState<any[]>([]);
  const [editGoldMap, setEditGoldMap] = useState<Record<string, string>>({});
  const [corpusMsg, setCorpusMsg] = useState('');

  // v126-v129: Pre-Submission Green-Code Gate & Window Board
  const [precheckRes, setPrecheckRes] = useState<any>(null);
  const [windowBoard, setWindowBoard] = useState<any>(null);
  const [benchmark, setBenchmark] = useState<any>(null);

  const handleRunDualCsv = async () => {
    if (!baseFile || !currFile) return;
    const fd = new FormData();
    fd.append('baseline_file', baseFile);
    fd.append('current_file', currFile);
    fd.append('key_column', keyCol);
    fd.append('amount_column', amtCol);
    const resp = await fetch('/api/prod-bridge/reconcile-csv', { method: 'POST', body: fd });
    setCsvRes(await resp.json());
  };

  const handleLoadCorpus = async () => {
    const res = await apiGet<{ samples: any[] }>('/api/core-prod/asr/corpus');
    setCorpusSamples(res.samples || []);
    const initMap: Record<string, string> = {};
    for (const s of res.samples || []) initMap[s.id] = s.gold_reference_text;
    setEditGoldMap(initMap);
  };

  const handleVerifySample = async (sampleId: string) => {
    const res = await apiPost<any>(`/api/ai/asr/corpus/${sampleId}/verify`, {
      gold_reference_text: editGoldMap[sampleId] || '',
    });
    setCorpusMsg(`✓ 样本 ${sampleId} 已人工核定为金标准（累计已核定 ${res.verified_total} 条，可直接导出 Whisper LoRA 训练）`);
    await handleLoadCorpus();
  };

  const handleRunPrecheck = async () => {
    const [gate, wb, bm] = await Promise.all([
      apiPost<any>('/api/v3/precheck/run', { table_name: 'rpt_east5_xdjj', regime: 'EAST 5.0' }),
      apiGet<any>('/api/v3/window-board'),
      apiGet<any>('/api/v3/benchmark'),
    ]);
    setPrecheckRes(gate);
    setWindowBoard(wb);
    setBenchmark(bm);
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-slate-900">RegPilot 3.0 实战指挥台（v121 ~ v140 GA）</h3>
          <p className="text-[11px] text-slate-500">
            报送前五维预检绿码合格证 · 双 CSV 真实大表主键对账 · 交互式 ASR 微调语料并排校对台 · 同业基准与窗口期大屏
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={handleRunPrecheck}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold cursor-pointer"
          >
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>一键跑报送前五维预检绿码 (v126)</span>
          </button>
          <button
            onClick={handleLoadCorpus}
            className="px-3 py-1.5 rounded-lg bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 text-xs font-medium cursor-pointer"
          >
            打开 ASR 语料并排校对台 (v124)
          </button>
        </div>
      </div>

      {/* v123: Dual CSV Reconcile Workbench */}
      <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-2">
        <div className="font-semibold text-slate-800 flex items-center gap-1.5">
          <FileSpreadsheet className="w-3.5 h-3.5 text-blue-600" />
          <span>双 CSV 真实大表主键对齐对账台 (v123：历史报送 vs 新集市跑批)</span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input type="file" accept=".csv" onChange={(e) => setBaseFile(e.target.files?.[0] || null)} className="text-[11px]" />
          <input type="file" accept=".csv" onChange={(e) => setCurrFile(e.target.files?.[0] || null)} className="text-[11px]" />
          <input value={keyCol} onChange={(e) => setKeyCol(e.target.value)} placeholder="主键列" className="px-2 py-1 rounded border border-slate-200 bg-white w-24 font-mono text-[11px]" />
          <input value={amtCol} onChange={(e) => setAmtCol(e.target.value)} placeholder="金额列" className="px-2 py-1 rounded border border-slate-200 bg-white w-24 font-mono text-[11px]" />
          <button
            onClick={handleRunDualCsv}
            disabled={!baseFile || !currFile}
            className="px-3 py-1 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-medium cursor-pointer"
          >
            开始大表对账
          </button>
        </div>
        {csvRes && (
          <div className="p-2.5 rounded bg-white border border-slate-200 text-[11px] space-y-1">
            <div className="font-semibold text-slate-800">
              匹配率 {csvRes.match_rate_pct}%（匹配 {csvRes.matched_rows} 行 / 差异 {csvRes.diff_count} 行 / 累计绝对差 ¥{Number(csvRes.total_abs_diff).toLocaleString()}）
            </div>
          </div>
        )}
      </div>

      {/* v124: Interactive ASR Corpus Studio */}
      {corpusSamples.length > 0 && (
        <div className="p-3 rounded-xl bg-amber-50/50 border border-amber-200 text-xs space-y-2">
          <div className="font-semibold text-amber-900">🎙️ 交互式 ASR 金标准语料并排校对台（{corpusSamples.length} 条）</div>
          {corpusMsg && <div className="text-[11px] text-emerald-700 font-medium">{corpusMsg}</div>}
          {corpusSamples.slice(0, 4).map((s: any) => (
            <div key={s.id} className="p-2.5 rounded-lg bg-white border border-amber-100 grid grid-cols-1 lg:grid-cols-12 gap-2 items-center">
              <div className="lg:col-span-5 text-[11px] text-slate-500">
                <span className="font-mono font-bold text-slate-700">{s.id}</span> 原文：{s.asr_raw_hypothesis}
              </div>
              <input
                value={editGoldMap[s.id] ?? ''}
                onChange={(e) => setEditGoldMap((prev) => ({ ...prev, [s.id]: e.target.value }))}
                className="lg:col-span-5 px-2 py-1 rounded border border-slate-200 text-[11px] font-mono"
              />
              <button
                onClick={() => handleVerifySample(s.id)}
                className="lg:col-span-2 px-2 py-1 rounded bg-amber-600 hover:bg-amber-700 text-white text-[11px] font-medium cursor-pointer"
              >
                {s.human_verified ? '✓ 已核定' : '核定金标准'}
              </button>
            </div>
          ))}
        </div>
      )}

      {/* v126-v129: Pre-Submission Green-Code Gate + Window Command Board + Peer Benchmark */}
      {precheckRes && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 text-xs">
          <div className="p-3.5 rounded-xl bg-emerald-50/60 border border-emerald-200 space-y-2">
            <div className="flex items-center justify-between font-bold text-emerald-900">
              <span className="flex items-center gap-1.5">
                <Award className="w-4 h-4 text-emerald-600" />
                <span>准予报送预检合格证：{precheckRes.certificate_id}</span>
              </span>
              <span className="px-2 py-0.5 rounded bg-emerald-600 text-white text-[10px]">{precheckRes.gate_code}</span>
            </div>
            <div className="text-[11px] text-emerald-800">
              目标表 {precheckRes.table_name}（{precheckRes.rows_inspected} 行）· 结论：{precheckRes.verdict}
            </div>
            <div className="space-y-1">
              {(precheckRes.dimensions || []).map((d: any) => (
                <div key={d.dim} className="flex items-center justify-between bg-white px-2.5 py-1 rounded border border-emerald-100 text-[11px]">
                  <span className="flex items-center gap-1">
                    <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                    {d.dim}
                  </span>
                  <span className="font-mono">{d.status} (缺陷 {d.defects})</span>
                </div>
              ))}
            </div>
          </div>

          {windowBoard && (
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
              <div className="font-bold text-slate-900 flex items-center gap-1.5">
                <Radio className="w-4 h-4 text-blue-600" />
                <span>四大监管制度报送窗口期指挥大屏 (v129)</span>
              </div>
              <div className="space-y-1">
                {(windowBoard.regimes || []).map((rg: any) => (
                  <div key={rg.regime} className="bg-white px-2.5 py-1.5 rounded border border-slate-200 flex items-center justify-between text-[11px]">
                    <div>
                      <span className="font-semibold text-slate-800">{rg.regime}</span>
                      <span className="ml-2 text-slate-400">剩 {rg.days_left} 天</span>
                    </div>
                    <span className={`px-1.5 py-0.5 rounded font-mono font-bold text-[10px] ${rg.light === 'GREEN' ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-800'}`}>
                      {rg.light} · {rg.readiness_pct}%
                    </span>
                  </div>
                ))}
              </div>
              {benchmark && (
                <div className="pt-1 text-[11px] text-slate-600">
                  同业对标：{benchmark.peer_group} — 一次通过率 <strong className="text-blue-700">{benchmark.metrics?.[0]?.our_bank}</strong>（同业中位数 {benchmark.metrics?.[0]?.peer_median}）
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
