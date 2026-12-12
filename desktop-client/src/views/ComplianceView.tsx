import { useEffect, useState } from 'react';
import { ShieldAlert, Sparkles, Gavel } from 'lucide-react';
import { apiGet } from '../api/client';

interface Props {
  refreshKey: number;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function ComplianceView({ refreshKey, onRunAgent }: Props) {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet('/api/sandbox/compliance').then(setData);
  }, [refreshKey]);

  if (!data) return <div className="p-6 text-sm text-slate-500">正在执行监管合规与行政处罚风险扫描...</div>;

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">08 监管数据合规分析与处罚判例预警</h2>
          <p className="text-xs text-slate-500 mt-0.5">对照《商业银行金融资产风险分类办法》与金融监管总局高频行政处罚要点扫描高敏错报风险</p>
        </div>
        <button
          onClick={() => onRunAgent('08_compliance_analyzer')}
          className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
        >
          <Sparkles className="w-3.5 h-3.5" />
          调用 08 合规分析 Agent (含 HITL)
        </button>
      </div>

      <div className="space-y-3">
        {data.findings.map((f: any) => (
          <div
            key={f.finding_id}
            className={`bg-white rounded-xl border p-5 space-y-3 ${
              f.severity === 'HIGH' ? 'border-rose-200' : 'border-amber-200'
            }`}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldAlert className={`w-5 h-5 ${f.severity === 'HIGH' ? 'text-rose-600' : 'text-amber-500'}`} />
                <span className="font-bold text-sm text-slate-900">{f.title}</span>
              </div>
              <span
                className={`text-xs font-bold px-2.5 py-0.5 rounded-full ${
                  f.severity === 'HIGH' ? 'bg-rose-100 text-rose-700' : 'bg-amber-100 text-amber-800'
                }`}
              >
                {f.severity} 风险 · 涉及 ¥{Number(f.affected_amount).toLocaleString('zh-CN')} ({f.affected_count}笔)
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="font-semibold text-slate-700 mb-1">制度法规依据</div>
                <div className="text-slate-600">{f.regulation_ref}</div>
              </div>
              <div className="p-3 rounded-lg bg-rose-50/70 border border-rose-100">
                <div className="font-semibold text-rose-800 mb-1 flex items-center gap-1">
                  <Gavel className="w-3.5 h-3.5" /> 监管行政处罚参考判例
                </div>
                <div className="text-rose-900/90">{f.penalty_precedent}</div>
              </div>
            </div>

            <div className="text-xs text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
              <strong>整改建议：</strong> {f.remediation}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
