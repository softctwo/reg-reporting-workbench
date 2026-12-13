interface TopStatusBannersProps {
  standup: any;
  onCloseStandup: () => void;
  autopilotRes: any;
  onCloseAutopilot: () => void;
  readiness: any;
}

export function TopStatusBanners({
  standup,
  onCloseStandup,
  autopilotRes,
  onCloseAutopilot,
  readiness,
}: TopStatusBannersProps) {
  return (
    <>
      {standup && (
        <div className="bg-amber-50/70 border border-amber-200 rounded-xl p-4 space-y-2">
          <div className="flex items-center justify-between text-xs font-semibold text-amber-900">
            <span>📋 驻场早会行动清单（{standup.date} · 待闭环核心差异 {standup.unresolved_diffs} 项）</span>
            <button onClick={onCloseStandup} className="text-amber-600 hover:text-amber-800 cursor-pointer">
              收起
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            {(standup.actions || []).map((a: any, i: number) => (
              <div key={i} className="bg-white rounded-lg p-2.5 border border-amber-100 text-xs flex items-start gap-2">
                <span
                  className={`px-1.5 py-0.5 rounded font-mono text-[10px] font-bold shrink-0 ${
                    a.priority === 'P0' ? 'bg-rose-100 text-rose-700' : 'bg-blue-100 text-blue-700'
                  }`}
                >
                  {a.priority}
                </span>
                <div>
                  <div className="font-semibold text-slate-800">{a.dept}</div>
                  <div className="text-slate-600 mt-0.5">{a.task}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {autopilotRes && (
        <div className="bg-indigo-50/70 border border-indigo-200 rounded-xl p-4 space-y-2">
          <div className="flex items-center justify-between text-xs font-semibold text-indigo-900">
            <span>✓ Auto-Pilot 五大核心引擎全链路自治演练已完成（{autopilotRes.completed_at}）</span>
            <button onClick={onCloseAutopilot} className="text-indigo-500 hover:text-indigo-700 cursor-pointer">
              收起
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-5 gap-2">
            {(autopilotRes.steps || []).map((st: any) => (
              <div key={st.step} className="bg-white rounded-lg p-2.5 border border-indigo-100 text-[11px]">
                <div className="font-bold text-indigo-700">
                  Step {st.step} · {st.name}
                </div>
                <div className="text-slate-600 mt-1">{st.summary}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {readiness && (
        <div className="bg-white px-4 py-3 rounded-xl border border-slate-200 space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold text-slate-800">五大核心环节交付就绪进度</span>
            <span className="font-bold text-blue-600">
              {readiness.completed_steps}/{readiness.total_steps} ({readiness.readiness_pct}%)
            </span>
          </div>
          <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-blue-600 transition-all duration-300"
              style={{ width: `${readiness.readiness_pct}%` }}
            />
          </div>
          <div className="flex flex-wrap gap-2">
            {(readiness.items || []).map((it: any) => (
              <span
                key={it.id}
                className={`text-[11px] px-2 py-0.5 rounded-full border ${
                  it.done
                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                    : 'bg-slate-50 text-slate-500 border-slate-200'
                }`}
              >
                {it.done ? '✓ ' : '○ '}
                {it.label}
              </span>
            ))}
          </div>
        </div>
      )}
    </>
  );
}
