import { useEffect, useState } from 'react';
import {
  ShieldAlert,
  CheckCircle2,
  Database,
  Scale,
  GitCompareArrows,
  Sparkles,
  History,
  ArrowRight,
} from 'lucide-react';
import { apiGet } from '../api/client';
import type { ModuleId } from '../types';

interface Props {
  refreshKey: number;
  onNavigate: (m: ModuleId) => void;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function OverviewView({ refreshKey, onNavigate, onRunAgent }: Props) {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiGet('/api/project/overview').then(setData).catch(console.error);
  }, [refreshKey]);

  if (!data) {
    return <div className="p-6 text-sm text-slate-500">正在加载服务端沙箱项目总览...</div>;
  }

  const k = data.kpis;
  const cards = [
    {
      label: '监管数据质量通过率',
      value: `${k.quality_pass_rate}%`,
      sub: 'DuckDB 实时检核 5 项核心规则',
      color: k.quality_pass_rate >= 100 ? 'text-emerald-600' : 'text-amber-600',
      icon: CheckCircle2,
      target: 'quality' as ModuleId,
    },
    {
      label: '新旧明细主键一致率',
      value: `${k.detail_match_rate}%`,
      sub: 'EAST 5.0 XDJJ vs 旧系统底表',
      color: 'text-indigo-600',
      icon: GitCompareArrows,
      target: 'detail_diff' as ModuleId,
    },
    {
      label: '监管合规高危预警',
      value: `${k.compliance_high_risks} 项`,
      sub: '含逾期112天分类偏离与城投普惠错标',
      color: k.compliance_high_risks > 0 ? 'text-rose-600' : 'text-emerald-600',
      icon: ShieldAlert,
      target: 'compliance' as ModuleId,
    },
    {
      label: '跨制度校验 (1104/EAST/金数)',
      value: k.cross_regime_passed,
      sub: '含委托贷款 1,200万 口径合理解释',
      color: 'text-sky-600',
      icon: Scale,
      target: 'cross_regime' as ModuleId,
    },
  ];

  return (
    <div className="p-6 space-y-6 max-w-6xl">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">{data.project_name}</h1>
          <p className="text-xs text-slate-500 mt-1">
            预设背景：公司现有“ODS贴源层 → RDM统一监管集市 → 报表/报文检核引擎”三层报送产品驻场实施工作台
          </p>
        </div>
        <button
          onClick={() => onRunAgent('01_policy_interpreter')}
          className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 shadow-xs cursor-pointer shrink-0"
        >
          <Sparkles className="w-3.5 h-3.5" />
          启动 AI 发文解读
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <button
              key={c.label}
              onClick={() => onNavigate(c.target)}
              className="bg-white rounded-xl border border-slate-200 p-4 text-left hover:border-indigo-300 hover:shadow-sm transition cursor-pointer"
            >
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>{c.label}</span>
                <Icon className={`w-4 h-4 ${c.color}`} />
              </div>
              <div className={`text-2xl font-bold mt-2 ${c.color}`}>{c.value}</div>
              <div className="text-[11px] text-slate-400 mt-1 flex items-center justify-between">
                <span className="truncate">{c.sub}</span>
                <ArrowRight className="w-3 h-3 shrink-0" />
              </div>
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-semibold text-sm text-slate-800">
              <Database className="w-4 h-4 text-indigo-600" />
              <span>服务端 DuckDB 三层数仓沙箱实时资产</span>
            </div>
            <span className="text-[11px] text-slate-400">全部统计由内存沙箱真实 SQL 计算</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            {Object.entries(data.table_counts).map(([tbl, cnt]) => {
              const layer = tbl.startsWith('ods_') ? 'ODS' : tbl.startsWith('rdm_') ? 'RDM' : 'RPT';
              return (
                <div key={tbl} className="p-3 rounded-lg bg-slate-50 border border-slate-200/80">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-slate-200 text-slate-700">{layer}</span>
                    <span className="text-sm font-bold text-slate-900">{String(cnt)} 行</span>
                  </div>
                  <div className="text-xs font-mono text-slate-600 mt-1.5 truncate">{tbl}</div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
          <div className="flex items-center gap-2 font-semibold text-sm text-slate-800">
            <History className="w-4 h-4 text-slate-600" />
            <span>不可篡改沙箱审计账本</span>
          </div>
          <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
            {data.recent_audit.map((log: any) => (
              <div key={log.id} className="text-[11px] p-2 rounded bg-slate-50 border border-slate-100">
                <div className="flex items-center justify-between font-medium text-slate-700">
                  <span className="truncate">{log.action}</span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-700">{log.status}</span>
                </div>
                <div className="text-slate-500 truncate mt-0.5">{log.target}</div>
                <div className="text-[10px] text-slate-400 mt-0.5">{log.actor} · {log.timestamp}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
