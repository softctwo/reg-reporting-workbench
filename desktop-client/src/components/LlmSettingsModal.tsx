import { useState } from 'react';
import { X, Cpu } from 'lucide-react';
import { apiPost } from '../api/client';
import type { HealthStatus } from '../types';

interface Props {
  open: boolean;
  onClose: () => void;
  llm: HealthStatus['llm'] | undefined;
  onSaved: () => Promise<void>;
}

export function LlmSettingsModal({ open, onClose, llm, onSaved }: Props) {
  const [mode, setMode] = useState(llm?.mode || 'builtin_domain');
  const [baseUrl, setBaseUrl] = useState(llm?.base_url || 'https://api.openai.com/v1');
  const [model, setModel] = useState(llm?.model || 'gpt-4o-mini');
  const [apiKey, setApiKey] = useState('');
  const [saving, setSaving] = useState(false);

  if (!open) return null;

  const handleSave = async () => {
    setSaving(true);
    try {
      await apiPost('/api/settings/llm', {
        mode,
        base_url: baseUrl,
        model,
        api_key: apiKey || undefined,
      });
      await onSaved();
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-xl shadow-xl border border-slate-200 w-full max-w-lg overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between bg-slate-50">
          <div className="flex items-center gap-2">
            <Cpu className="w-4 h-4 text-amber-500" />
            <span className="font-semibold text-sm text-slate-900">双模 AI 推理引擎配置</span>
          </div>
          <button onClick={onClose} className="p-1 rounded hover:bg-slate-200 cursor-pointer">
            <X className="w-4 h-4 text-slate-500" />
          </button>
        </div>

        <div className="p-5 space-y-4 text-xs">
          <div className="space-y-2">
            <label className="font-semibold text-slate-700 block">推理运行模式</label>
            <div className="grid grid-cols-2 gap-2.5">
              <button
                onClick={() => setMode('builtin_domain')}
                className={`p-3 rounded-lg border text-left cursor-pointer ${
                  mode === 'builtin_domain' ? 'border-indigo-600 bg-indigo-50 text-indigo-900' : 'border-slate-200 text-slate-600'
                }`}
              >
                <div className="font-semibold">内置高保真领域推演</div>
                <div className="text-[11px] opacity-80 mt-0.5">零外部依赖，真实驱动 DuckDB 沙箱</div>
              </button>
              <button
                onClick={() => setMode('openai_compatible')}
                className={`p-3 rounded-lg border text-left cursor-pointer ${
                  mode === 'openai_compatible' ? 'border-indigo-600 bg-indigo-50 text-indigo-900' : 'border-slate-200 text-slate-600'
                }`}
              >
                <div className="font-semibold">OpenAI / DeepSeek / Qwen</div>
                <div className="text-[11px] opacity-80 mt-0.5">连接真实大模型增强推理总结</div>
              </button>
            </div>
          </div>

          {mode === 'openai_compatible' && (
            <div className="space-y-3 pt-1">
              <div>
                <label className="block text-slate-600 mb-1">API Base URL</label>
                <input
                  value={baseUrl}
                  onChange={(e) => setBaseUrl(e.target.value)}
                  className="w-full border border-slate-200 rounded-md px-3 py-1.5"
                />
              </div>
              <div>
                <label className="block text-slate-600 mb-1">模型名称 (Model)</label>
                <input
                  value={model}
                  onChange={(e) => setModel(e.target.value)}
                  className="w-full border border-slate-200 rounded-md px-3 py-1.5"
                />
              </div>
              <div>
                <label className="block text-slate-600 mb-1">API Key（仅保存在服务端内存，不落盘）</label>
                <input
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder="sk-..."
                  className="w-full border border-slate-200 rounded-md px-3 py-1.5"
                />
              </div>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button onClick={onClose} className="px-3.5 py-1.5 rounded-md border border-slate-200 text-slate-600 cursor-pointer">
              取消
            </button>
            <button
              onClick={handleSave}
              disabled={saving}
              className="px-4 py-1.5 rounded-md bg-indigo-600 hover:bg-indigo-700 text-white font-medium cursor-pointer"
            >
              {saving ? '保存中...' : '应用配置'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
