import { useEffect, useState } from 'react';
import { Sparkles, Microscope } from 'lucide-react';
import { apiGet } from '../api/client';

interface Props {
  refreshKey: number;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
  onOpenAttribution: (issueKey: string) => void;
}

export function DetailReconcileView({ refreshKey, onRunAgent, onOpenAttribution }: Props) {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet('/api/sandbox/reconcile/detail').then(setData);
  }, [refreshKey]);

  if (!data) return <div className="p-6 text-sm text-slate-500">正在执行 DuckDB 主键级全量明细对账...</div>;

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">06 明细数据比对分析 (主键级 Full Outer Join)</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            左表：{data.left_table} ｜ 右表：{data.right_table}
          </p>
        </div>
        <button
          onClick={() => onRunAgent('06_detail_reconciler')}
          className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
        >
          <Sparkles className="w-3.5 h-3.5" />
          调用 06 明细比对 Agent
        </button>
      </div>

      <div className="grid grid-cols-4 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500">对账总记录数</div>
          <div className="text-2xl font-bold text-slate-900 mt-1">{data.total_records}</div>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500">完全一致笔数</div>
          <div className="text-2xl font-bold text-emerald-600 mt-1">{data.matched_count}</div>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500">存在差异笔数</div>
          <div className="text-2xl font-bold text-rose-600 mt-1">{data.diff_count}</div>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500">明细一致率</div>
          <div className="text-2xl font-bold text-indigo-600 mt-1">{data.match_rate_pct}%</div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <div className="px-4 py-3 bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-700">
          差异明细清单（点击任意行一键穿透四层血缘归因）
        </div>
        <table className="w-full text-xs">
          <thead className="bg-slate-50/60 text-slate-500 border-b border-slate-200">
            <tr>
              <th className="text-left py-2.5 px-3">借据号 (PK)</th>
              <th className="text-left py-2.5 px-3">客户名称</th>
              <th className="text-left py-2.5 px-3">差异类型</th>
              <th className="text-right py-2.5 px-3">新集市欠息</th>
              <th className="text-right py-2.5 px-3">旧系统欠息</th>
              <th className="text-left py-2.5 px-3">差异摘要</th>
              <th className="text-left py-2.5 px-3">操作</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.diff_rows.map((r: any) => (
              <tr key={r.xdjjh} className="hover:bg-slate-50">
                <td className="py-2.5 px-3 font-mono font-bold text-slate-800">{r.xdjjh}</td>
                <td className="py-2.5 px-3 text-slate-700">{r.khmc}</td>
                <td className="py-2.5 px-3">
                  <span
                    className={`px-2 py-0.5 rounded-full text-[11px] font-mono ${
                      r.diff_type === 'LEFT_ONLY' ? 'bg-amber-100 text-amber-800' : 'bg-rose-100 text-rose-700'
                    }`}
                  >
                    {r.diff_type}
                  </span>
                </td>
                <td className="py-2.5 px-3 text-right font-mono">{r.new_qxje ?? '-'}</td>
                <td className="py-2.5 px-3 text-right font-mono">{r.legacy_qxje ?? '-'}</td>
                <td className="py-2.5 px-3 text-rose-700">{r.diff_summary}</td>
                <td className="py-2.5 px-3">
                  <button
                    onClick={() => onOpenAttribution(r.xdjjh)}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded bg-indigo-50 hover:bg-indigo-100 text-indigo-700 cursor-pointer"
                  >
                    <Microscope className="w-3 h-3" /> 归因
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
