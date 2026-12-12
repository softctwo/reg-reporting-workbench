import { useEffect, useState } from 'react';
import { FileText, Sparkles, Tag, Upload, Plus } from 'lucide-react';
import { apiGet } from '../api/client';

interface Props {
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function PolicyView({ onRunAgent }: Props) {
  const [policies, setPolicies] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<string>('');
  const [showImport, setShowImport] = useState(false);
  const [impTitle, setImpTitle] = useState('');
  const [impText, setImpText] = useState('');
  const [impFile, setImpFile] = useState<File | null>(null);
  const [importing, setImporting] = useState(false);

  const loadPolicies = () => {
    apiGet<{ policies: any[] }>('/api/workspace/policies').then((res) => {
      setPolicies(res.policies);
      if (res.policies.length > 0 && !selectedId) setSelectedId(res.policies[0].id);
    });
  };

  useEffect(() => {
    loadPolicies();
  }, []);

  const handleImport = async () => {
    setImporting(true);
    try {
      const fd = new FormData();
      fd.append('title', impTitle);
      fd.append('raw_text', impText);
      fd.append('regime', '1104 / EAST 5.0 / 人行金数');
      if (impFile) fd.append('file', impFile);
      const res = await fetch('/api/workspace/policies/import', { method: 'POST', body: fd });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setPolicies((prev) => [data.policy, ...prev]);
      setSelectedId(data.policy.id);
      setShowImport(false);
      setImpTitle('');
      setImpText('');
      setImpFile(null);
    } finally {
      setImporting(false);
    }
  };

  const current = policies.find((p) => p.id === selectedId);

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">01 监管发文解读工作区</h2>
          <p className="text-xs text-slate-500 mt-0.5">对照红头文件原文与 AI 结构化变更条款，自动识别受影响的 1104 / EAST 5.0 / 人行金数报送表</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowImport((v) => !v)}
            className="px-3.5 py-2 rounded-lg bg-white hover:bg-slate-50 border border-slate-300 text-slate-700 text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Upload className="w-3.5 h-3.5 text-indigo-600" />
            导入本地发文 (.docx/.txt)
          </button>
          <button
            onClick={() => onRunAgent('01_policy_interpreter', { policy_id: selectedId })}
            className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5" />
            调用 01 发文解读 Agent
          </button>
        </div>
      </div>

      {showImport && (
        <div className="bg-white rounded-xl border border-indigo-200 p-4 space-y-3 text-xs shadow-xs">
          <div className="font-semibold text-indigo-900 flex items-center gap-1.5">
            <Plus className="w-4 h-4" /> 上传本地监管红头文件（Word .docx / TXT / Markdown）或直接粘贴原文
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <input
              value={impTitle}
              onChange={(e) => setImpTitle(e.target.value)}
              placeholder="发文标题（留空则自动按文件名识别）"
              className="border border-slate-200 rounded-md px-3 py-1.5"
            />
            <input
              type="file"
              accept=".docx,.txt,.md"
              onChange={(e) => setImpFile(e.target.files?.[0] || null)}
              className="border border-slate-200 rounded-md px-3 py-1 bg-slate-50"
            />
          </div>
          <textarea
            value={impText}
            onChange={(e) => setImpText(e.target.value)}
            rows={3}
            placeholder="或者直接粘贴监管发文条文内容，如：金规〔2026〕108号 一、严禁..."
            className="w-full border border-slate-200 rounded-md p-2.5"
          />
          <div className="flex justify-end gap-2">
            <button onClick={() => setShowImport(false)} className="px-3 py-1.5 rounded border border-slate-200 text-slate-600 cursor-pointer">
              取消
            </button>
            <button
              onClick={handleImport}
              disabled={importing}
              className="px-4 py-1.5 rounded bg-indigo-600 hover:bg-indigo-700 text-white font-medium cursor-pointer"
            >
              {importing ? '解析中...' : '解析并纳入项目上下文'}
            </button>
          </div>
        </div>
      )}

      <div className="flex gap-2">
        {policies.map((p) => (
          <button
            key={p.id}
            onClick={() => setSelectedId(p.id)}
            className={`px-3.5 py-2 rounded-lg border text-xs font-medium cursor-pointer ${
              selectedId === p.id
                ? 'bg-indigo-50 border-indigo-300 text-indigo-800'
                : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            {p.doc_no} · {p.regime}
          </button>
        ))}
      </div>

      {current && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
            <div className="flex items-center gap-2 text-rose-700 font-semibold text-sm border-b border-rose-100 pb-2.5">
              <FileText className="w-4 h-4" />
              <span>{current.doc_no} · 红头文件原文</span>
            </div>
            <div className="text-sm font-bold text-slate-900">{current.title}</div>
            <div className="text-[11px] text-slate-400">
              发文机构：{current.authority} ｜ 生效日期：{current.effective_date}
            </div>
            <div className="text-xs leading-7 text-slate-700 whitespace-pre-wrap bg-slate-50 p-4 rounded-lg border border-slate-100">
              {current.raw_text}
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
            <div className="font-semibold text-sm text-slate-800 border-b border-slate-100 pb-2.5">
              AI 结构化条款拆解与影响评估（{current.clauses.length} 项）
            </div>
            <div className="space-y-3">
              {current.clauses.map((c: any) => (
                <div key={c.clause_id} className="p-3.5 rounded-lg border border-slate-200 bg-slate-50/60 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
                      <Tag className="w-3.5 h-3.5 text-indigo-500" />
                      {c.clause_id} · {c.change_type}
                    </span>
                    <span
                      className={`text-[11px] px-2 py-0.5 rounded-full font-medium ${
                        c.impact_level === '高' ? 'bg-rose-100 text-rose-700' : 'bg-amber-100 text-amber-700'
                      }`}
                    >
                      影响等级：{c.impact_level}
                    </span>
                  </div>
                  <div className="text-xs text-slate-700 leading-relaxed">{c.summary}</div>
                  <div className="text-[11px] text-indigo-700 bg-indigo-50 px-2.5 py-1.5 rounded">
                    实施动作：{c.action_required}
                  </div>
                  <div className="flex flex-wrap gap-1 pt-0.5">
                    {c.target_tables.map((t: string) => (
                      <span key={t} className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-200 text-slate-700">
                        {t}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
