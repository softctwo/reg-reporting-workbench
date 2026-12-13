import { useEffect, useState } from 'react';
import { CalendarRange, Download, Users } from 'lucide-react';
import { apiGet } from '../api/client';

interface Props {
  refreshKey: number;
}

export function WbsPlannerView({ refreshKey }: Props) {
  const [teamSize, setTeamSize] = useState(4);
  const [plan, setPlan] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/project/wbs?team_size=${teamSize}`).then(setPlan).catch(console.error);
  }, [teamSize, refreshKey]);

  if (!plan) return <div className="p-6 text-sm text-slate-500">正在基于当前资产规模测算项目 WBS 排期...</div>;

  const totalWeeks = Math.max(1, plan.estimated_weeks);

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <CalendarRange className="w-5 h-5 text-indigo-600" />
            AI 实施工作量估算 & WBS 里程碑甘特排期计划
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            基于当前项目 RDM 表规模（{plan.basis.table_count} 张表、{plan.basis.unmapped_fields} 个待补全字段、{plan.basis.regime_count} 套制度）自动测算人天与里程碑周期
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <div className="flex items-center gap-2 bg-white border border-slate-200 rounded-lg px-3 py-1.5">
            <Users className="w-3.5 h-3.5 text-indigo-600" />
            <span className="text-slate-600">投入人数：</span>
            <input
              type="range"
              min={2}
              max={12}
              value={teamSize}
              onChange={(e) => setTeamSize(Number(e.target.value))}
              className="w-24 accent-indigo-600"
            />
            <span className="font-mono font-bold text-indigo-700 w-8">{teamSize}人</span>
          </div>
          <a
            href={`/api/project/wbs/export.xlsx?team_size=${teamSize}`}
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-medium flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" />
            导出 Excel 排期表 (.xlsx)
          </a>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <div className="text-xs text-slate-500">预估总工作量</div>
          <div className="text-2xl font-bold text-indigo-700 mt-1">{plan.total_person_days} 人天</div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <div className="text-xs text-slate-500">预计交付总工期 ({teamSize} 人并行)</div>
          <div className="text-2xl font-bold text-emerald-600 mt-1">约 {plan.estimated_weeks} 周</div>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <div className="text-xs text-slate-500">测算数据基准</div>
          <div className="text-sm font-bold text-slate-800 mt-2">
            {plan.source_mode === 'enterprise_catalog' ? '已挂载企业级真实 Mapping 资产库' : 'RegPilot 标准银行基线模型'}
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
        <div className="text-xs font-semibold text-slate-800">WBS 里程碑甘特视图（W1 ~ W{totalWeeks}）</div>
        <div className="space-y-3">
          {plan.tasks.map((t: any, idx: number) => {
            const leftPct = ((t.start_week - 1) / totalWeeks) * 100;
            const widthPct = Math.max(8, (t.duration_weeks / totalWeeks) * 100);
            const colors = ['bg-indigo-500', 'bg-sky-500', 'bg-violet-500', 'bg-amber-500', 'bg-rose-500', 'bg-emerald-500'];
            return (
              <div key={t.code} className="space-y-1 text-xs">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-mono font-bold text-indigo-700 mr-2">{t.code}</span>
                    <span className="font-semibold text-slate-800">{t.name}</span>
                    <span className="text-[11px] text-slate-400 ml-2">{t.owner_role}</span>
                  </div>
                  <div className="font-mono text-[11px] text-slate-600">
                    {t.person_days} 人天 · W{t.start_week} → W{t.end_week}
                  </div>
                </div>
                <div className="relative h-6 bg-slate-100 rounded-md overflow-hidden">
                  <div
                    className={`absolute top-0.5 bottom-0.5 rounded ${colors[idx % colors.length]} text-white text-[10px] px-2 flex items-center truncate`}
                    style={{ left: `${Math.min(leftPct, 90)}%`, width: `${Math.min(widthPct, 100 - leftPct)}%` }}
                  >
                    {t.deliverable}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
