import { useEffect, useState } from 'react';
import { Sparkles, AlertTriangle, CheckCircle2, Microscope } from 'lucide-react';
import { apiGet } from '../api/client';

interface Props {
  refreshKey: number;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
  onOpenAttribution: (issueKey: string) => void;
}

export function InitHistCompareView({ refreshKey, onRunAgent, onOpenAttribution }: Props) {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet('/api/sandbox/reconcile/init-hist?threshold_pct=5.0').then(setData);
  }, [refreshKey]);

  if (!data) return <div className="p-6 text-sm text-slate-500">正在比对初始化报表与历史报送数据...</div>;

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">05 报表初始化数据与历史报送数据比对</h2>
          <p className="text-xs text-slate-500 mt-0.5">对比 1104 G01 本期初始化快照与上期已报送快照，自动预警超 ±{data.threshold_pct}% 环比波动指标</p>
        </div>
        <button
          onClick={() => onRunAgent('05_report_init_comparator')}
          className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
        >
          <Sparkles className="w-3.5 h-3.5" />
          调用 05 历史比对 Agent
        </button>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <table className="w-full text-xs">
          <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
            <tr>
              <th className="text-left py-2.5 px-3">指标代码</th>
              <th className="text-left py-2.5 px-3">指标名称</th>
              <th className="text-right py-2.5 px-3">上期历史报送 (元)</th>
              <th className="text-right py-2.5 px-3">本期初始化 (元)</th>
              <th className="text-right py-2.5 px-3">差额 (元)</th>
              <th className="text-right py-2.5 px-3">环比波动</th>
              <th className="text-left py-2.5 px-3">AI 异动诊断</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.metrics.map((m: any) => (
              <tr key={m.item_code} className={m.status === 'ANOMALY' ? 'bg-rose-50/50' : 'hover:bg-slate-50'}>
                <td className="py-3 px-3 font-mono font-bold text-slate-800">{m.item_code}</td>
                <td className="py-3 px-3 font-medium text-slate-800">{m.item_name}</td>
                <td className="py-3 px-3 text-right font-mono text-slate-600">
                  {Number(m.hist_amount).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                </td>
                <td className="py-3 px-3 text-right font-mono font-semibold text-slate-900">
                  {Number(m.init_amount).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                </td>
                <td className="py-3 px-3 text-right font-mono text-slate-700">
                  {m.diff_amount >= 0 ? '+' : ''}
                  {Number(m.diff_amount).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                </td>
                <td className="py-3 px-3 text-right">
                  <span
                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-mono font-semibold ${
                      m.status === 'ANOMALY' ? 'bg-rose-100 text-rose-700' : 'bg-emerald-100 text-emerald-700'
                    }`}
                  >
                    {m.status === 'ANOMALY' ? <AlertTriangle className="w-3 h-3" /> : <CheckCircle2 className="w-3 h-3" />}
                    {m.variance_pct >= 0 ? '+' : ''}
                    {m.variance_pct}%
                  </span>
                </td>
                <td className="py-3 px-3 text-slate-600 max-w-xs">
                  <div>{m.hint}</div>
                  {m.status === 'ANOMALY' && (
                    <button
                      onClick={() => onOpenAttribution(m.item_code)}
                      className="mt-1 inline-flex items-center gap-1 text-[11px] text-indigo-600 hover:underline cursor-pointer"
                    >
                      <Microscope className="w-3 h-3" /> 穿透归因至源系统明细
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
