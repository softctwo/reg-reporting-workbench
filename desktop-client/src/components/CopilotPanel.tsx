import { useState } from 'react';
import {
  Bot,
  Wrench,
  CheckCircle2,
  XCircle,
  ShieldAlert,
  Send,
  Sparkles,
  Loader2,
  Trash2,
} from 'lucide-react';
import type { AgentSpec, CopilotEvent, HitlRequest } from '../types';

interface Props {
  agents: AgentSpec[];
  events: CopilotEvent[];
  hitlRequests: HitlRequest[];
  running: boolean;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
  onHitlDecision: (req: HitlRequest, approved: boolean) => Promise<void>;
  onClearEvents: () => void;
}

export function CopilotPanel({
  agents,
  events,
  hitlRequests,
  running,
  onRunAgent,
  onHitlDecision,
  onClearEvents,
}: Props) {
  const [selectedAgent, setSelectedAgent] = useState('01_policy_interpreter');
  const [prompt, setPrompt] = useState('');

  const pendingHitl = hitlRequests.filter((r) => r.status === 'PENDING');

  const handleSend = async () => {
    if (running) return;
    const text = prompt.trim();
    setPrompt('');
    await onRunAgent(selectedAgent, text ? { prompt: text } : undefined);
  };

  return (
    <aside className="w-96 bg-white border-l border-slate-200 flex flex-col shrink-0 overflow-hidden">
      <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between bg-slate-50">
        <div className="flex items-center gap-2">
          <Bot className="w-4 h-4 text-indigo-600" />
          <span className="font-semibold text-sm text-slate-800">桌面办公智能体 (Office Copilot)</span>
        </div>
        <button
          onClick={onClearEvents}
          className="p-1 text-slate-400 hover:text-slate-600 rounded cursor-pointer"
          title="清空对话流"
        >
          <Trash2 className="w-3.5 h-3.5" />
        </button>
      </div>

      {pendingHitl.length > 0 && (
        <div className="p-3 bg-amber-50/90 border-b border-amber-200 space-y-2 max-h-64 overflow-y-auto">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-800">
            <ShieldAlert className="w-4 h-4 text-amber-600" />
            <span>待签批高危操作门禁 ({pendingHitl.length})</span>
          </div>
          {pendingHitl.map((req) => (
            <div key={req.id} className="bg-white rounded-lg border border-amber-200 p-2.5 shadow-xs space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono text-amber-700 bg-amber-100 px-1.5 py-0.5 rounded">
                  {req.id} · {req.risk_level}
                </span>
                <span className="text-[11px] text-slate-400">{req.action_type}</span>
              </div>
              <div className="text-xs font-semibold text-slate-800">{req.title}</div>
              <div className="text-[11px] text-slate-500">{req.impact_scope}</div>
              <div className="flex items-center gap-2 pt-1">
                <button
                  onClick={() => onHitlDecision(req, true)}
                  className="flex-1 flex items-center justify-center gap-1 py-1.5 rounded bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium cursor-pointer"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  批准并签发令牌
                </button>
                <button
                  onClick={() => onHitlDecision(req, false)}
                  className="px-3 py-1.5 rounded bg-slate-100 hover:bg-rose-100 hover:text-rose-700 text-slate-600 text-xs font-medium cursor-pointer"
                >
                  <XCircle className="w-3.5 h-3.5 inline mr-0.5" />
                  驳回
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="flex-1 overflow-y-auto p-3 space-y-2.5 bg-slate-50/40">
        {events.length === 0 ? (
          <div className="text-center py-10 px-4 text-slate-400 space-y-2">
            <Sparkles className="w-7 h-7 mx-auto text-indigo-300" />
            <div className="text-xs font-medium text-slate-500">13 个金融监管专项 Agent 已就绪</div>
            <p className="text-[11px] leading-relaxed">
              可在左侧各业务工作区点击“AI Agent 深度分析”，或直接在下方选择任意专项 Agent 发起沙箱指令。
            </p>
          </div>
        ) : (
          events.map((ev) => {
            if (ev.type === 'thought') {
              return (
                <div key={ev.id} className="text-xs bg-indigo-50/70 border border-indigo-100 rounded-lg p-2.5 text-slate-700">
                  <div className="font-semibold text-indigo-700 mb-1 flex items-center justify-between">
                    <span>[思考] {ev.agent_name || ev.agent_id}</span>
                    <span className="text-[10px] text-indigo-400 font-normal">{ev.timestamp}</span>
                  </div>
                  <div className="leading-relaxed">{ev.content}</div>
                </div>
              );
            }
            if (ev.type === 'tool_call') {
              return (
                <div key={ev.id} className="text-[11px] bg-slate-900 text-sky-300 rounded-lg p-2 font-mono">
                  <div className="flex items-center gap-1.5 text-slate-400 mb-0.5">
                    <Wrench className="w-3 h-3 text-sky-400" />
                    <span>Sandbox Tool Call</span>
                  </div>
                  <div className="break-all">{ev.content}</div>
                </div>
              );
            }
            if (ev.type === 'hitl_required') {
              return (
                <div key={ev.id} className="text-xs bg-amber-50 border border-amber-200 text-amber-900 rounded-lg p-2.5">
                  <div className="font-semibold mb-0.5">⚠️ 触发安全门禁 (HITL)</div>
                  <div>{ev.content}</div>
                </div>
              );
            }
            if (ev.type === 'result') {
              return (
                <div key={ev.id} className="text-xs bg-white border border-slate-200 rounded-lg p-3 shadow-xs text-slate-800">
                  <div className="font-semibold text-emerald-700 mb-1 flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>{ev.title || 'Agent 实施结论'}</span>
                  </div>
                  <div className="leading-relaxed whitespace-pre-wrap">{ev.content}</div>
                </div>
              );
            }
            return (
              <div key={ev.id} className="text-xs bg-slate-100 rounded-lg p-2.5 text-slate-700">
                {ev.content}
              </div>
            );
          })
        )}
        {running && (
          <div className="flex items-center gap-2 text-xs text-indigo-600 px-2 py-1">
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
            <span>服务端沙箱推理与工具执行中...</span>
          </div>
        )}
      </div>

      <div className="p-3 border-t border-slate-200 bg-white space-y-2">
        <select
          value={selectedAgent}
          onChange={(e) => setSelectedAgent(e.target.value)}
          className="w-full text-xs border border-slate-200 rounded-md px-2.5 py-1.5 bg-slate-50 text-slate-700 focus:outline-none focus:border-indigo-500"
        >
          {agents.map((a) => (
            <option key={a.id} value={a.id}>
              {a.id} · {a.name}
            </option>
          ))}
        </select>
        <div className="flex gap-1.5">
          <input
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            placeholder="输入实施指令或直接点击执行..."
            className="flex-1 text-xs border border-slate-200 rounded-md px-2.5 py-1.5 focus:outline-none focus:border-indigo-500"
          />
          <button
            onClick={handleSend}
            disabled={running}
            className="px-3 py-1.5 rounded-md bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-xs font-medium flex items-center gap-1 cursor-pointer"
          >
            <Send className="w-3.5 h-3.5" />
            执行
          </button>
        </div>
      </div>
    </aside>
  );
}
