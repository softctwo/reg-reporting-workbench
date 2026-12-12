import { ShieldCheck, FileCode2, Cpu, Server, Activity, PanelRightClose, PanelRightOpen } from 'lucide-react';
import type { HealthStatus } from '../types';

interface Props {
  health: HealthStatus | null;
  pendingHitlCount: number;
  copilotOpen: boolean;
  onToggleCopilot: () => void;
  onOpenSpecs: () => void;
  onOpenLlmSettings: () => void;
}

export function TopBar({
  health,
  pendingHitlCount,
  copilotOpen,
  onToggleCopilot,
  onOpenSpecs,
  onOpenLlmSettings,
}: Props) {
  return (
    <header className="h-13 bg-slate-900 text-slate-100 border-b border-slate-800 px-4 flex items-center justify-between select-none shrink-0">
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 rounded-lg bg-indigo-500 flex items-center justify-center font-bold text-sm tracking-tight shadow-sm">
          RP
        </div>
        <div>
          <div className="flex items-center gap-2">
            <span className="font-semibold text-sm tracking-wide">RegPilot 监管报送实施工作台</span>
            <span className="text-[11px] px-1.5 py-0.5 rounded bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
              桌面办公智能体 · SDD v5.0
            </span>
          </div>
          <div className="text-[11px] text-slate-400">
            某城商行 2026年Q4 统一监管报送升级项目（1104 / EAST 5.0 / 人行金融基础数据）
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2.5 text-xs">
        <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-800 border border-slate-700">
          <span
            className={`w-2 h-2 rounded-full ${health?.status === 'ok' ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'}`}
          />
          <Server className="w-3.5 h-3.5 text-slate-400" />
          <span className="text-slate-200">
            {health?.status === 'ok'
              ? `服务端沙箱在线 · ${health.agents_loaded} Agents · ${health.hosts_online} Hosts`
              : '服务端沙箱连接中...'}
          </span>
        </div>

        <div className="hidden xl:flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-emerald-950/60 border border-emerald-800/60 text-emerald-300">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>数据不出沙箱 · HITL 强门禁</span>
        </div>

        <button
          onClick={onOpenSpecs}
          className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 transition cursor-pointer"
          title="查看 SDD 13个Agent YAML 契约规范"
        >
          <FileCode2 className="w-3.5 h-3.5 text-sky-400" />
          <span>SDD 规范契约</span>
        </button>

        <button
          onClick={onOpenLlmSettings}
          className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 transition cursor-pointer"
          title="配置双模推理引擎"
        >
          <Cpu className="w-3.5 h-3.5 text-amber-400" />
          <span>{health?.llm.mode === 'openai_compatible' ? `LLM: ${health.llm.model}` : '内置高保真领域引擎'}</span>
        </button>

        <button
          onClick={onToggleCopilot}
          className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-indigo-600 hover:bg-indigo-500 text-white transition cursor-pointer relative"
        >
          {copilotOpen ? <PanelRightClose className="w-3.5 h-3.5" /> : <PanelRightOpen className="w-3.5 h-3.5" />}
          <span>办公智能体</span>
          {pendingHitlCount > 0 && (
            <span className="ml-0.5 px-1.5 py-0.2 rounded-full bg-rose-500 text-[10px] font-bold">
              {pendingHitlCount}
            </span>
          )}
        </button>
      </div>
    </header>
  );
}
