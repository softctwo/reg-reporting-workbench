import { useEffect, useState } from 'react';
import {
  ShieldAlert,
  CheckCircle2,
  Scale,
  GitCompareArrows,
  Sparkles,
  History,
  ArrowRight,
  Package,
  Award,
  Network,
} from 'lucide-react';
import { apiGet } from '../api/client';
import type { ModuleId } from '../types';
import { LineageSvgGraph } from '../components/LineageSvgGraph';

interface Props {
  refreshKey: number;
  onNavigate: (m: ModuleId) => void;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function OverviewView({ refreshKey, onNavigate, onRunAgent }: Props) {
  const [data, setData] = useState<any>(null);
  const [readiness, setReadiness] = useState<any>(null);

  useEffect(() => {
    Promise.all([apiGet('/api/project/overview'), apiGet('/api/project/readiness')])
      .then(([ov, rd]) => {
        setData(ov);
        setReadiness(rd);
      })
      .catch(console.error);
  }, [refreshKey]);

  if (!data) {
    return <div className="p-6 text-sm text-slate-500">正在加载服务端沙箱项目总览...</div>;
  }

  const k = data.kpis;
  const cards = [
    {
      label: '监管数据质量通过率',
      value: `${k.quality_pass_rate}%`,
      sub: '含内置检核 + 动态 SQL 规则',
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
      sub: '逾期112天分类偏离 · 城投普惠错标',
      color: k.compliance_high_risks > 0 ? 'text-rose-600' : 'text-emerald-600',
      icon: ShieldAlert,
      target: 'compliance' as ModuleId,
    },
    {
      label: '跨制度校验 (1104/EAST/金数)',
      value: k.cross_regime_passed,
      sub: '委托贷款 1,200万 口径合理解释',
      color: 'text-sky-600',
      icon: Scale,
      target: 'cross_regime' as ModuleId,
    },
  ];

  const score = readiness?.score ?? 0;
  const dashOffset = 226 - (226 * Math.min(100, Math.max(0, score))) / 100;

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">{data.project_name}</h1>
          <p className="text-xs text-slate-500 mt-1">
            RegPilot 超级交付引擎 · 覆盖 13 个专项 Agent、150+ 真实 RDM 资产挂载、NL2SQL 问数与一键全套交付大礼包
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <a
            href="/api/delivery/full-kit.zip"
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium flex items-center gap-1.5 shadow-xs"
          >
            <Package className="w-3.5 h-3.5" />
            一键打包全套 8 合 1 交付大礼包 (.zip)
          </a>
          <button
            onClick={() => onRunAgent('01_policy_interpreter')}
            className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 shadow-xs cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5" />
            启动 AI 发文解读
          </button>
        </div>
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

      {readiness && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="bg-white rounded-xl border border-slate-200 p-4 flex items-center gap-4">
            <div className="relative w-22 h-22 shrink-0">
              <svg viewBox="0 0 84 84" className="w-22 h-22 -rotate-90">
                <circle cx="42" cy="42" r="36" fill="none" stroke="#e2e8f0" strokeWidth="7" />
                <circle
                  cx="42"
                  cy="42"
                  r="36"
                  fill="none"
                  stroke={score >= 90 ? '#10b981' : score >= 75 ? '#6366f1' : '#f59e0b'}
                  strokeWidth="7"
                  strokeDasharray="226"
                  strokeDashoffset={dashOffset}
                  strokeLinecap="round"
                />
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="text-lg font-bold text-slate-900">{score}</span>
                <span className="text-[9px] text-slate-400">就绪度</span>
              </div>
            </div>
            <div className="space-y-1">
              <div className="flex items-center gap-1.5 text-xs font-bold text-slate-900">
                <Award className="w-4 h-4 text-indigo-600" />
                <span>项目交付就绪度评估</span>
              </div>
              <div className="text-xs font-semibold text-indigo-700">{readiness.grade}</div>
              <p className="text-[11px] text-slate-500 leading-relaxed">
                在 ETL 沙箱修复 IT-MAP-001/002 并推进工单闭环后，评分将实时攀升至 A 级。
              </p>
            </div>
          </div>

          <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-4 space-y-2.5">
            <div className="text-xs font-semibold text-slate-800">五维交付健康度实时指标</div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-2">
              {readiness.dimensions.map((d: any) => (
                <div key={d.name} className="space-y-1 text-xs">
                  <div className="flex justify-between text-[11px]">
                    <span className="text-slate-600">{d.name} <span className="text-slate-400">({d.weight})</span></span>
                    <span className="font-mono font-semibold text-slate-800">{d.score}%</span>
                  </div>
                  <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full ${d.score >= 90 ? 'bg-emerald-500' : d.score >= 70 ? 'bg-indigo-500' : 'bg-amber-500'}`}
                      style={{ width: `${Math.min(100, d.score)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-4 space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-semibold text-sm text-slate-800">
              <Network className="w-4 h-4 text-indigo-600" />
              <span>交互式三层监管数仓血缘拓扑（点击任意节点直达对应工作区）</span>
            </div>
            <span className="text-[11px] text-rose-600">● 红点表示存在待修复缺陷</span>
          </div>
          <LineageSvgGraph tableCounts={data.table_counts} onNavigate={onNavigate} />
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
          <div className="flex items-center gap-2 font-semibold text-sm text-slate-800">
            <History className="w-4 h-4 text-slate-600" />
            <span>不可篡改沙箱审计账本</span>
          </div>
          <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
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
