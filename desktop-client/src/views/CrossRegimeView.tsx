import { useEffect, useState } from 'react';
import { Scale, Sparkles, CheckCircle2, Info } from 'lucide-react';
import { apiGet } from '../api/client';

interface Props {
  refreshKey: number;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function CrossRegimeView({ refreshKey, onRunAgent }: Props) {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet('/api/sandbox/cross-regime').then(setData);
  }, [refreshKey]);

  if (!data) return <div className="p-6 text-sm text-slate-500">正在运行 1104 / EAST 5.0 / 人行金融基础数据跨制度校验...</div>;

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">09 跨监管制度校验矩阵 (1104 ↔ EAST 5.0 ↔ 人行金融基础数据)</h2>
          <p className="text-xs text-slate-500 mt-0.5">依据 specs/domain/cross_regime_rules.yaml 在服务端沙箱实时聚合核对，自动区分“制度口径天然差异”与“真错误”</p>
        </div>
        <button
          onClick={() => onRunAgent('09_cross_regime_validator')}
          className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
        >
          <Sparkles className="w-3.5 h-3.5" />
          调用 09 跨制度校验 Agent
        </button>
      </div>

      <div className="space-y-3">
        {data.checks.map((c: any) => (
          <div key={c.rule_id} className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Scale className="w-4 h-4 text-indigo-600" />
                <span className="font-mono text-xs font-bold text-indigo-700">{c.rule_id}</span>
                <span className="font-semibold text-sm text-slate-900">{c.name}</span>
              </div>
              <span
                className={`inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-full ${
                  c.status === 'PASS'
                    ? 'bg-emerald-100 text-emerald-700'
                    : 'bg-sky-100 text-sky-800'
                }`}
              >
                {c.status === 'PASS' ? <CheckCircle2 className="w-3.5 h-3.5" /> : <Info className="w-3.5 h-3.5" />}
                {c.status === 'PASS' ? '零差额通过' : '口径差异已精确解释'}
              </span>
            </div>

            <div className="grid grid-cols-3 gap-3 text-xs">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-slate-500">{c.left_regime} 口径余额</div>
                <div className="font-mono font-bold text-slate-900 text-base mt-1">
                  ¥{Number(c.left_val).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-slate-500">{c.right_regime} 口径余额</div>
                <div className="font-mono font-bold text-slate-900 text-base mt-1">
                  ¥{Number(c.right_val).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-slate-500">跨制度差额 (右 - 左)</div>
                <div className={`font-mono font-bold text-base mt-1 ${c.delta === 0 ? 'text-emerald-600' : 'text-sky-700'}`}>
                  ¥{Number(c.delta).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                </div>
              </div>
            </div>

            <div className="text-xs text-slate-700 bg-slate-50 px-3 py-2 rounded-lg border border-slate-100">
              <strong>AI 口径解释：</strong> {c.explanation}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
