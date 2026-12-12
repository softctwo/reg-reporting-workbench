import { useEffect, useState } from 'react';
import { FileSpreadsheet, Download, Sparkles } from 'lucide-react';
import { apiGet } from '../api/client';

const DOC_TYPES = [
  { id: 'BRD', label: '业务需求分析说明书 (BRD)' },
  { id: 'MAPPING', label: 'IT-Mapping 映射设计规范' },
  { id: 'TEST_REPORT', label: 'UAT 数据测试与合规比对报告' },
  { id: 'INTERVIEW_KIT', label: '分部门业务调研访谈提纲' },
];

interface Props {
  refreshKey: number;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function DeliveryDocsView({ refreshKey, onRunAgent }: Props) {
  const [docType, setDocType] = useState('TEST_REPORT');
  const [doc, setDoc] = useState<any>(null);

  useEffect(() => {
    const url = docType === 'INTERVIEW_KIT' ? '/api/docs/interview-kit' : `/api/docs/delivery/${docType}`;
    apiGet(url).then(setDoc);
  }, [docType, refreshKey]);

  const handleDownload = () => {
    if (!doc) return;
    const blob = new Blob([doc.markdown_content], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `RegPilot_${docType}_2026Q4.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="p-6 space-y-5 max-w-5xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">10 项目交付文档自动生成</h2>
          <p className="text-xs text-slate-500 mt-0.5">动态聚合发文条款、元数据、IT-Mapping、质量测试与跨制度校验实测数据，一键导出标准交付件</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => onRunAgent('10_delivery_doc_writer', { doc_type: docType })}
            className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5" />
            AI 重新汇编文档
          </button>
          <a
            href={docType === 'INTERVIEW_KIT' ? '/api/docs/interview-kit/export?format=docx' : `/api/docs/delivery/${docType}/export?format=docx`}
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" />
            导出 Word (.docx)
          </a>
          <a
            href="/api/delivery/full-kit.zip"
            className="px-3.5 py-2 rounded-lg bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" />
            全套 8 合 1 交付包 (.zip)
          </a>
          <button
            onClick={handleDownload}
            className="px-3.5 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            导出 Markdown (.md)
          </button>
        </div>
      </div>

      <div className="flex gap-2">
        {DOC_TYPES.map((d) => (
          <button
            key={d.id}
            onClick={() => setDocType(d.id)}
            className={`px-3.5 py-2 rounded-lg border text-xs font-medium flex items-center gap-1.5 cursor-pointer ${
              docType === d.id
                ? 'bg-indigo-50 border-indigo-300 text-indigo-800'
                : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            <FileSpreadsheet className="w-3.5 h-3.5" />
            {d.label}
          </button>
        ))}
      </div>

      {doc && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs">
          <pre className="text-xs leading-7 text-slate-800 whitespace-pre-wrap font-sans">
            {doc.markdown_content}
          </pre>
        </div>
      )}
    </div>
  );
}
