import { useEffect, useState } from 'react';
import { Microscope, Sparkles, ArrowDown, Wrench } from 'lucide-react';
import { apiGet } from '../api/client';

const PRESET_ISSUES = [
  { key: 'LN20260009', label: 'LN20260009 · 欠息少报 ¥42,500' },
  { key: 'LN20260005', label: 'LN20260005 · 国标行业码 C3985 空值' },
  { key: 'LN20260018', label: 'LN20260018 · 普惠小微环比激增 +14.76%' },
  { key: 'LN20260014', label: 'LN20260014 · 逾期112天仍报关注类' },
];

interface Props {
  initialIssueKey: string;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function AttributionView({ initialIssueKey, onRunAgent }: Props) {
  const [issueKey, setIssueKey] = useState(initialIssueKey || 'LN20260009');
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    if (initialIssueKey) setIssueKey(initialIssueKey);
  }, [initialIssueKey]);

  useEffect(() => {
    apiGet(`/api/sandbox/attribution/${issueKey}`).then(setData);
  }, [issueKey]);

  return (
    <div className="p-6 space-y-5 max-w-5xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">07 数据问题四层血缘归因分析</h2>
          <p className="text-xs text-slate-500 mt-0.5">沿 RPT 报送层 → RDM 集市层 → IT-Mapping 规则 → ODS 源系统自动逆向取证并生成修复 SQL 补丁</p>
        </div>
        <button
          onClick={() => onRunAgent('07_issue_attribution', { issue_key: issueKey })}
          className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
        >
          <Sparkles className="w-3.5 h-3.5" />
          调用 07 归因分析 Agent
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {PRESET_ISSUES.map((p) => (
          <button
            key={p.key}
            onClick={() => setIssueKey(p.key)}
            className={`px-3 py-1.5 rounded-lg border text-xs font-medium cursor-pointer ${
              issueKey === p.key
                ? 'bg-indigo-600 text-white border-indigo-600'
                : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
            }`}
          >
            {p.label}
          </button>
        ))}
      </div>

      {data && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-2">
            <div className="flex items-center gap-2 text-rose-700 font-bold text-sm">
              <Microscope className="w-4 h-4" />
              <span>{data.title}</span>
            </div>
            <div className="inline-block text-xs px-2.5 py-1 rounded bg-amber-100 text-amber-900 font-semibold">
              定位根因层级：{data.root_cause_layer}
            </div>
            <p className="text-xs text-slate-700 leading-relaxed pt-1">{data.root_cause_desc}</p>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-2">
            <div className="text-xs font-semibold text-slate-800 mb-3">四层血缘逆向穿透证据链 (RPT → RDM → IT-Mapping → ODS)</div>
            <div className="space-y-2">
              {data.evidence_chain.map((step: any, idx: number) => (
                <div key={idx}>
                  <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between gap-4">
                    <span className="font-mono text-xs font-bold text-indigo-700 shrink-0">{step.layer}</span>
                    <span className="text-xs text-slate-700 font-mono text-right">{step.value}</span>
                  </div>
                  {idx < data.evidence_chain.length - 1 && (
                    <div className="flex justify-center py-0.5 text-slate-300">
                      <ArrowDown className="w-4 h-4" />
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="bg-slate-950 rounded-xl border border-slate-800 p-4 text-slate-100 space-y-2">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-400">
              <Wrench className="w-4 h-4" />
              <span>AI 自动生成修复建议 / SQL 补丁（关联映射：{data.mapping_id}）</span>
            </div>
            <pre className="text-xs font-mono text-sky-300 whitespace-pre-wrap bg-slate-900 p-3 rounded-lg">
              {data.fix_sql}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
