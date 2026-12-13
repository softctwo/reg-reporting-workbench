import { useState } from 'react';
import { Mic, Search, Database, GitBranch, Upload, CheckCircle2 } from 'lucide-react';
import { apiGet, apiPost } from '../../api/client';

interface Props {
  onAudioTranscribed?: (data: any) => void;
}

export function ProductionSuiteDrawer({ onAudioTranscribed }: Props) {
  const [ragQuery, setRagQuery] = useState('行业分类码 欠息');
  const [ragRes, setRagRes] = useState<any>(null);
  const [policyText, setPolicyText] = useState('新版 EAST 5.0 要求增补绿色金融 G44 子分类，并将表外欠息合并计入 qxje 字段');
  const [impactRes, setImpactRes] = useState<any>(null);
  const [sampleRes, setSampleRes] = useState<any>(null);
  const [audioMsg, setAudioMsg] = useState('');

  const handleAudioUpload = async (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('target_table', 'rpt_east5_xdjj');
    const resp = await fetch('/api/ai/asr/transcribe-audio', { method: 'POST', body: fd });
    const data = await resp.json();
    setAudioMsg(
      `✓ 音频 ${data.audio_filename} 已由 [${data.asr_backend}] 注入 ${data.hotwords_injected_count} 个数仓热词完成转写与纠偏（修正 ${data.asr_correction?.correction_count || 0} 处错听）`
    );
    onAudioTranscribed?.(data);
  };

  const handleRagSearch = async () => {
    const res = await apiGet<any>(`/api/ai/rag/search?q=${encodeURIComponent(ragQuery)}&top_k=5`);
    setRagRes(res);
  };

  const handleImpact = async () => {
    const res = await apiPost<any>('/api/prod-bridge/policy-impact', { policy_change_text: policyText });
    setImpactRes(res);
  };

  const handleExternalSample = async () => {
    const res = await apiPost<any>('/api/prod-bridge/external-dq-sample', {
      table_name: 'rpt_east5_xdjj',
      dialect: 'PostgreSQL/GaussDB',
      sample_limit: 500,
    });
    setSampleRes(res);
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-slate-900">Phase 2 & 3 深度 AI 与生产实战直通车（v89 ~ v96）</h3>
          <p className="text-[11px] text-slate-500">
            真实会议录音热词转写 · 跨库本地 RAG 判例检索 · 外部数据库只读限流采样 DQ · 政策修订六层血缘穿透影响分析
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-violet-600 hover:bg-violet-700 text-white text-xs font-medium cursor-pointer">
            <Mic className="w-3.5 h-3.5" />
            <span>上传会议录音 .wav/.mp3 (v90)</span>
            <input
              type="file"
              accept=".wav,.mp3,.m4a,.txt"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleAudioUpload(f);
              }}
            />
          </label>
          <button
            onClick={handleExternalSample}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-medium cursor-pointer"
          >
            <Database className="w-3.5 h-3.5 text-blue-600" />
            <span>外库只读采样 DQ 探活 (v94)</span>
          </button>
        </div>
      </div>

      {audioMsg && (
        <div className="p-2.5 rounded-lg bg-violet-50 border border-violet-200 text-xs text-violet-900 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-violet-600 shrink-0" />
          <span>{audioMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 text-xs">
        {/* Local RAG Precedent Search */}
        <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
          <div className="font-semibold text-slate-800 flex items-center gap-1.5">
            <Search className="w-3.5 h-3.5 text-blue-600" />
            <span>本地 RAG 跨库判例/资产/避坑检索 (v91)</span>
          </div>
          <div className="flex gap-2">
            <input
              value={ragQuery}
              onChange={(e) => setRagQuery(e.target.value)}
              className="flex-1 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white text-xs"
              placeholder="输入关键词，如：五级分类 / 普惠小微 / 欠息"
            />
            <button
              onClick={handleRagSearch}
              className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-medium cursor-pointer"
            >
              检索判例
            </button>
          </div>
          {ragRes && (
            <div className="space-y-1.5 max-h-40 overflow-auto">
              {(ragRes.hits || []).map((h: any) => (
                <div key={h.id} className="p-2 rounded bg-white border border-slate-200">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-slate-800">{h.title}</span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-blue-50 text-blue-700">{h.source}</span>
                  </div>
                  <div className="text-[11px] text-slate-600 mt-0.5">{h.content}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Policy Lineage Impact Graph */}
        <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
          <div className="font-semibold text-slate-800 flex items-center gap-1.5">
            <GitBranch className="w-3.5 h-3.5 text-emerald-600" />
            <span>监管修订发文六层血缘穿透影响分析 (v96)</span>
          </div>
          <div className="flex gap-2">
            <input
              value={policyText}
              onChange={(e) => setPolicyText(e.target.value)}
              className="flex-1 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white text-xs"
            />
            <button
              onClick={handleImpact}
              className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-medium cursor-pointer shrink-0"
            >
              穿透评估
            </button>
          </div>
          {impactRes && (
            <div className="space-y-1 max-h-40 overflow-auto">
              <div className="text-[11px] font-semibold text-emerald-800">
                穿透波及 {impactRes.impacted_layers} 层 · {impactRes.impacted_assets_count} 项资产 · 预估改造 {impactRes.total_est_man_days} 人天
              </div>
              {(impactRes.impact_matrix || []).map((it: any, idx: number) => (
                <div key={idx} className="p-1.5 rounded bg-white border border-slate-200 flex items-center justify-between gap-2 text-[11px]">
                  <span>
                    <strong className="text-slate-800">[{it.layer}]</strong> {it.asset} — {it.action}
                  </span>
                  <span className="font-mono text-amber-700 shrink-0">{it.est_days}d</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {sampleRes && (
        <div className="p-3 rounded-lg bg-slate-900 text-emerald-300 font-mono text-[11px] space-y-1">
          <div className="text-slate-300">
            只读限流探测 ({sampleRes.dialect}) · 采样 {sampleRes.sampled_rows} 行 · 告警字段 {sampleRes.alert_columns} 个
          </div>
          <div>{sampleRes.readonly_sample_sql}</div>
        </div>
      )}
    </div>
  );
}
