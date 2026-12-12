import { useEffect, useState } from 'react';
import { CalendarClock, Download, Sparkles } from 'lucide-react';
import { apiGet } from '../api/client';

interface Props {
  refreshKey: number;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function WeeklyReportView({ refreshKey, onRunAgent }: Props) {
  const [weekLabel, setWeekLabel] = useState('2026年第50周');
  const [report, setReport] = useState<any>(null);

  useEffect(() => {
    apiGet(`/api/docs/weekly?week_label=${encodeURIComponent(weekLabel)}`).then(setReport);
  }, [weekLabel, refreshKey]);

  const handleDownload = () => {
    if (!report) return;
    const blob = new Blob([report.markdown_content], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `监管报送项目周报_${weekLabel}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="p-6 space-y-5 max-w-5xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">11 项目周报智能生成</h2>
          <p className="text-xs text-slate-500 mt-0.5">自动采集本周工作台真实测试通过率、缺陷归因关闭状态、跨制度校验与部署历史</p>
        </div>
        <div className="flex items-center gap-2">
          <input
            value={weekLabel}
            onChange={(e) => setWeekLabel(e.target.value)}
            className="text-xs border border-slate-200 bg-white rounded-lg px-3 py-2 w-36"
          />
          <button
            onClick={() => onRunAgent('11_weekly_report_writer', { week_label: weekLabel })}
            className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5" />
            调用 11 周报 Agent
          </button>
          <a
            href={`/api/docs/weekly/export?week_label=${encodeURIComponent(weekLabel)}&format=docx`}
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" />
            导出 Word (.docx)
          </a>
          <button
            onClick={handleDownload}
            className="px-3.5 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" />
            导出 MD
          </button>
        </div>
      </div>

      {report && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-3">
          <div className="flex items-center gap-2 text-indigo-700 font-semibold text-sm border-b border-slate-100 pb-2">
            <CalendarClock className="w-4 h-4" />
            <span>{report.title}</span>
          </div>
          <pre className="text-xs leading-7 text-slate-800 whitespace-pre-wrap font-sans">
            {report.markdown_content}
          </pre>
        </div>
      )}
    </div>
  );
}
