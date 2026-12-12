import { useEffect, useState } from 'react';
import { Kanban, Plus, Building2, ArrowRightCircle } from 'lucide-react';
import { apiGet, apiPost, apiPut } from '../api/client';

const COLUMNS = [
  { id: 'OPEN', label: '待定位 / 待处理', badge: 'bg-rose-100 text-rose-700' },
  { id: 'IN_PROGRESS', label: '研发修复中', badge: 'bg-indigo-100 text-indigo-700' },
  { id: 'BANK_REVIEW', label: '待行方确认', badge: 'bg-amber-100 text-amber-800' },
  { id: 'CLOSED', label: '已闭环关闭', badge: 'bg-emerald-100 text-emerald-700' },
];

interface Props {
  refreshKey: number;
  onRefreshAll: () => void;
}

export function TicketBoardView({ refreshKey, onRefreshAll }: Props) {
  const [projData, setProjData] = useState<any>(null);
  const [ticketData, setTicketData] = useState<any>(null);
  const [newTitle, setNewTitle] = useState('');
  const [newOwner, setNewOwner] = useState('张伟(ETL实施顾问)');
  const [newSeverity, setNewSeverity] = useState('HIGH');

  const loadAll = async () => {
    const [p, t] = await Promise.all([apiGet('/api/projects'), apiGet('/api/tickets')]);
    setProjData(p);
    setTicketData(t);
  };

  useEffect(() => {
    loadAll();
  }, [refreshKey]);

  const handleSwitchProject = async (pid: string) => {
    await apiPost(`/api/projects/${pid}/switch`, {});
    await loadAll();
    onRefreshAll();
  };

  const handleCreateTicket = async () => {
    if (!newTitle.trim()) return;
    await apiPost('/api/tickets', {
      title: newTitle.trim(),
      category: '实施现场缺陷',
      severity: newSeverity,
      owner: newOwner,
    });
    setNewTitle('');
    await loadAll();
    onRefreshAll();
  };

  const handleMove = async (ticketId: string, nextStatus: string) => {
    await apiPut(`/api/tickets/${ticketId}/status`, { status: nextStatus });
    await loadAll();
    onRefreshAll();
  };

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <Kanban className="w-5 h-5 text-indigo-600" />
            多项目空间管理 & 实施缺陷整改工单闭环看板
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            支持多银行项目空间切换，测试/比对/合规缺陷工单全流程流转并自动汇总进《项目周报》
          </p>
        </div>
        {ticketData && (
          <div className="text-xs px-3 py-1.5 rounded-lg bg-white border border-slate-200 font-semibold text-slate-700">
            工单闭环率：<span className="text-emerald-600">{ticketData.closure_rate_pct}%</span> ({ticketData.closed}/{ticketData.total})
          </div>
        )}
      </div>

      {projData && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {projData.projects.map((p: any) => (
            <button
              key={p.id}
              onClick={() => handleSwitchProject(p.id)}
              className={`p-3.5 rounded-xl border text-left transition cursor-pointer ${
                projData.active_project_id === p.id
                  ? 'bg-indigo-50/70 border-indigo-400 shadow-xs'
                  : 'bg-white border-slate-200 hover:border-slate-300'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono font-bold text-indigo-700 flex items-center gap-1">
                  <Building2 className="w-3.5 h-3.5" /> {p.id}
                </span>
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">{p.bank_type}</span>
              </div>
              <div className="font-semibold text-xs text-slate-900 mt-1">{p.name}</div>
              <div className="text-[11px] text-slate-500 mt-1">{p.stage} · {p.regimes.join(' / ')}</div>
            </button>
          ))}
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 p-3.5 flex flex-wrap gap-2 text-xs">
        <input
          value={newTitle}
          onChange={(e) => setNewTitle(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleCreateTicket()}
          placeholder="登记新的实施缺陷或行方待确认事项..."
          className="flex-1 border border-slate-200 rounded-lg px-3 py-1.5 min-w-[240px]"
        />
        <select value={newSeverity} onChange={(e) => setNewSeverity(e.target.value)} className="border border-slate-200 rounded-lg px-2.5 py-1.5 bg-slate-50">
          <option value="HIGH">高危 (HIGH)</option>
          <option value="MEDIUM">中危 (MEDIUM)</option>
          <option value="LOW">低危 (LOW)</option>
        </select>
        <input
          value={newOwner}
          onChange={(e) => setNewOwner(e.target.value)}
          className="border border-slate-200 rounded-lg px-2.5 py-1.5 w-40"
        />
        <button
          onClick={handleCreateTicket}
          className="px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-medium flex items-center gap-1 cursor-pointer"
        >
          <Plus className="w-3.5 h-3.5" /> 新建工单
        </button>
      </div>

      {ticketData && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
          {COLUMNS.map((col, colIdx) => {
            const list = ticketData.tickets.filter((t: any) => t.status === col.id);
            const nextCol = COLUMNS[colIdx + 1];
            return (
              <div key={col.id} className="bg-slate-100/80 rounded-xl border border-slate-200 p-3 space-y-2.5">
                <div className="flex items-center justify-between text-xs font-semibold">
                  <span className={`px-2 py-0.5 rounded-full ${col.badge}`}>{col.label}</span>
                  <span className="text-slate-500 font-mono">{list.length}</span>
                </div>
                <div className="space-y-2">
                  {list.map((t: any) => (
                    <div key={t.id} className="bg-white rounded-lg border border-slate-200 p-3 space-y-1.5 shadow-2xs text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-[10px] font-bold text-slate-500">{t.id}</span>
                        <span
                          className={`text-[10px] px-1.5 py-0.5 rounded font-semibold ${
                            t.severity === 'HIGH' ? 'bg-rose-100 text-rose-700' : 'bg-amber-100 text-amber-800'
                          }`}
                        >
                          {t.severity}
                        </span>
                      </div>
                      <div className="font-medium text-slate-800 leading-snug">{t.title}</div>
                      <div className="text-[11px] text-slate-400">{t.owner} · {t.category}</div>
                      {nextCol && (
                        <button
                          onClick={() => handleMove(t.id, nextCol.id)}
                          className="w-full mt-1 py-1 rounded bg-slate-50 hover:bg-indigo-50 text-indigo-700 border border-slate-200 text-[11px] flex items-center justify-center gap-1 cursor-pointer"
                        >
                          <ArrowRightCircle className="w-3 h-3" /> 推进至「{nextCol.label}」
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
