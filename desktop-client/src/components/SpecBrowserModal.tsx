import { useState } from 'react';
import { X, FileCode2, ShieldAlert } from 'lucide-react';
import type { AgentSpec } from '../types';

interface Props {
  open: boolean;
  onClose: () => void;
  agents: AgentSpec[];
  domainYamls: Record<string, string>;
}

export function SpecBrowserModal({ open, onClose, agents, domainYamls }: Props) {
  const [selectedKey, setSelectedKey] = useState<string>(agents[0]?.id || '01_policy_interpreter');

  if (!open) return null;

  const selectedAgent = agents.find((a) => a.id === selectedKey);
  const yamlText = selectedAgent ? selectedAgent.raw_yaml : domainYamls[selectedKey] || '';

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-6">
      <div className="bg-white rounded-xl shadow-2xl border border-slate-200 w-full max-w-5xl h-[82vh] flex flex-col overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between bg-slate-50">
          <div className="flex items-center gap-2">
            <FileCode2 className="w-5 h-5 text-indigo-600" />
            <div>
              <h3 className="font-semibold text-sm text-slate-900">SDD 规范契约浏览器（Single Source of Truth）</h3>
              <p className="text-xs text-slate-500">服务端运行时实时加载的 13 份 Agent YAML 契约与领域元数据规范</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1.5 rounded hover:bg-slate-200 text-slate-500 cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 flex overflow-hidden">
          <div className="w-72 border-r border-slate-200 overflow-y-auto p-3 space-y-3 bg-slate-50/50">
            <div>
              <div className="text-[11px] font-semibold text-slate-400 uppercase px-2 mb-1">13 个专项 Agent 契约</div>
              {agents.map((a) => (
                <button
                  key={a.id}
                  onClick={() => setSelectedKey(a.id)}
                  className={`w-full text-left px-2.5 py-2 rounded-md text-xs flex items-center justify-between cursor-pointer ${
                    selectedKey === a.id ? 'bg-indigo-600 text-white font-medium' : 'text-slate-700 hover:bg-slate-200/70'
                  }`}
                >
                  <span className="truncate">{a.id}</span>
                  {a.hitl_required && (
                    <ShieldAlert className={`w-3.5 h-3.5 shrink-0 ${selectedKey === a.id ? 'text-amber-300' : 'text-amber-500'}`} />
                  )}
                </button>
              ))}
            </div>
            <div>
              <div className="text-[11px] font-semibold text-slate-400 uppercase px-2 mb-1">领域元数据与跨制度规范</div>
              {Object.keys(domainYamls).map((k) => (
                <button
                  key={k}
                  onClick={() => setSelectedKey(k)}
                  className={`w-full text-left px-2.5 py-2 rounded-md text-xs cursor-pointer ${
                    selectedKey === k ? 'bg-indigo-600 text-white font-medium' : 'text-slate-700 hover:bg-slate-200/70'
                  }`}
                >
                  {k}
                </button>
              ))}
            </div>
          </div>

          <div className="flex-1 bg-slate-950 text-slate-100 p-4 overflow-auto">
            <pre className="text-xs leading-relaxed whitespace-pre-wrap font-mono">{yamlText}</pre>
          </div>
        </div>
      </div>
    </div>
  );
}
