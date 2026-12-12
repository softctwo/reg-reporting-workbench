import { useEffect, useState } from 'react';
import { Network, Sparkles, ArrowRight } from 'lucide-react';
import { apiGet } from '../api/client';

interface Props {
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function MetadataView({ onRunAgent }: Props) {
  const [meta, setMeta] = useState<any>(null);
  const [activeLayer, setActiveLayer] = useState<'ALL' | 'ODS' | 'RDM' | 'RPT'>('ALL');

  useEffect(() => {
    apiGet('/api/workspace/metadata').then(setMeta);
  }, []);

  if (!meta) return <div className="p-6 text-sm text-slate-500">加载三层元数据目录...</div>;

  const tables: any[] = meta.schema.tables || [];
  const edges: any[] = meta.schema.lineage_edges || [];
  const filtered = activeLayer === 'ALL' ? tables : tables.filter((t) => t.layer === activeLayer);

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">02 元数据业务分析与三层血缘图谱</h2>
          <p className="text-xs text-slate-500 mt-0.5">基于 specs/domain/metadata_schema.yaml 动态加载 ODS 贴源层 → RDM 统一监管集市 → RPT 报送层字段模型</p>
        </div>
        <button
          onClick={() => onRunAgent('02_metadata_analyst')}
          className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
        >
          <Sparkles className="w-3.5 h-3.5" />
          调用 02 元数据分析 Agent
        </button>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-800">
          <Network className="w-4 h-4 text-indigo-600" />
          <span>三层监管数仓血缘拓扑 (ODS → RDM → RPT)</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
          {edges.map((e, idx) => (
            <div key={idx} className="flex items-center justify-between gap-2 p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-xs">
              <span className="font-mono font-semibold text-slate-700">{e.source}</span>
              <div className="flex items-center gap-1 text-[11px] text-indigo-600">
                <span className="px-2 py-0.5 rounded bg-indigo-50 border border-indigo-100">{e.relation}</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
              <span className="font-mono font-semibold text-emerald-700">{e.target}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="flex gap-2">
        {(['ALL', 'ODS', 'RDM', 'RPT'] as const).map((l) => (
          <button
            key={l}
            onClick={() => setActiveLayer(l)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium border cursor-pointer ${
              activeLayer === l ? 'bg-slate-900 text-white border-slate-900' : 'bg-white text-slate-600 border-slate-200'
            }`}
          >
            {l === 'ALL' ? '全部层次' : `${l} 层`}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {filtered.map((t) => (
          <div key={t.table_name} className="bg-white rounded-xl border border-slate-200 overflow-hidden">
            <div className="px-4 py-3 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-indigo-100 text-indigo-700">{t.layer}</span>
                  <span className="font-mono text-xs font-bold text-slate-900">{t.table_name}</span>
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">{t.cn_name} · {t.source_system}</div>
              </div>
              <span className="text-xs font-semibold text-slate-600">
                {meta.table_counts[t.table_name] ?? 0} 行
              </span>
            </div>
            <table className="w-full text-xs">
              <thead className="bg-slate-50/70 text-slate-500 border-b border-slate-100">
                <tr>
                  <th className="text-left py-2 px-3">字段名</th>
                  <th className="text-left py-2 px-3">类型</th>
                  <th className="text-left py-2 px-3">中文业务口径</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {t.columns.map((col: any) => (
                  <tr key={col.name} className="hover:bg-slate-50">
                    <td className="py-1.5 px-3 font-mono text-slate-800">
                      {col.name} {col.pk && <span className="text-[10px] text-amber-600 font-bold">PK</span>}
                    </td>
                    <td className="py-1.5 px-3 font-mono text-slate-500">{col.type}</td>
                    <td className="py-1.5 px-3 text-slate-700">{col.cn_name}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </div>
    </div>
  );
}
