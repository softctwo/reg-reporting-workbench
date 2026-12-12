import { useEffect, useState } from 'react';
import { CheckCircle2, XCircle, Sparkles, Microscope } from 'lucide-react';
import { apiGet } from '../api/client';

interface Props {
  refreshKey: number;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
  onOpenAttribution: (issueKey: string) => void;
}

export function QualityTestView({ refreshKey, onRunAgent, onOpenAttribution }: Props) {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet('/api/sandbox/quality-tests').then(setData);
  }, [refreshKey]);

  if (!data) return <div className="p-6 text-sm text-slate-500">运行 DuckDB 监管数据检核规则...</div>;

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">04 监管数据质量测试工作区</h2>
          <p className="text-xs text-slate-500 mt-0.5">实时在服务端数仓沙箱执行主键唯一、非空值域、总分勾稽与业务逻辑检核，点击失败样本一键穿透归因</p>
        </div>
        <button
          onClick={() => onRunAgent('04_reg_data_tester')}
          className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
        >
          <Sparkles className="w-3.5 h-3.5" />
          调用 04 数据测试 Agent
        </button>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500">检核规则总数</div>
          <div className="text-2xl font-bold text-slate-900 mt-1">{data.total_rules}</div>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500">当前通过率</div>
          <div className={`text-2xl font-bold mt-1 ${data.pass_rate_pct === 100 ? 'text-emerald-600' : 'text-amber-600'}`}>
            {data.pass_rate_pct}%
          </div>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500">失败规则数</div>
          <div className={`text-2xl font-bold mt-1 ${data.failed_rules === 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
            {data.failed_rules}
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <table className="w-full text-xs">
          <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
            <tr>
              <th className="text-left py-2.5 px-3">规则编号</th>
              <th className="text-left py-2.5 px-3">制度 / 目标表</th>
              <th className="text-left py-2.5 px-3">检核规则名称</th>
              <th className="text-left py-2.5 px-3">类别</th>
              <th className="text-left py-2.5 px-3">结果</th>
              <th className="text-left py-2.5 px-3">失败样本 / 操作</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.checks.map((c: any) => (
              <tr key={c.rule_id} className="hover:bg-slate-50">
                <td className="py-2.5 px-3 font-mono font-semibold text-slate-800">{c.rule_id}</td>
                <td className="py-2.5 px-3">
                  <span className="font-medium text-slate-700">{c.regime}</span>
                  <div className="text-[11px] font-mono text-slate-400">{c.table}</div>
                </td>
                <td className="py-2.5 px-3 text-slate-800">{c.rule_name}</td>
                <td className="py-2.5 px-3 text-slate-500">{c.category}</td>
                <td className="py-2.5 px-3">
                  {c.status === 'PASS' ? (
                    <span className="inline-flex items-center gap-1 text-emerald-700 bg-emerald-100 px-2 py-0.5 rounded-full">
                      <CheckCircle2 className="w-3 h-3" /> 通过
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-rose-700 bg-rose-100 px-2 py-0.5 rounded-full">
                      <XCircle className="w-3 h-3" /> 失败 ({c.failed_count}笔)
                    </span>
                  )}
                </td>
                <td className="py-2.5 px-3">
                  {c.sample_keys?.length > 0 ? (
                    <button
                      onClick={() => onOpenAttribution(c.sample_keys[0])}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 cursor-pointer"
                    >
                      <Microscope className="w-3 h-3" />
                      归因穿透 ({c.sample_keys.join(', ')})
                    </button>
                  ) : (
                    <span className="text-slate-400">{c.detail || '全部符合规范'}</span>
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
