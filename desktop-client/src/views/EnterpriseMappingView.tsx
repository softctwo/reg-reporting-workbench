import { useEffect, useState } from 'react';
import {
  FolderOpen,
  Search,
  DatabaseZap,
  FlaskConical,
  CheckCircle2,
  XCircle,
  Layers,
  Download,
  Sparkles,
  Radar,
} from 'lucide-react';
import { apiGet, apiPost } from '../api/client';

interface Props {
  onRefreshAll: () => void;
}

export function EnterpriseMappingView({ onRefreshAll }: Props) {
  const [dirPath, setDirPath] = useState('');
  const [summary, setSummary] = useState<any>(null);
  const [tables, setTables] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [regime, setRegime] = useState('');
  const [subTab, setSubTab] = useState<'catalog' | 'ai_fill' | 'impact' | 'version_diff'>('catalog');
  const [oldCsvFile, setOldCsvFile] = useState<File | null>(null);
  const [newCsvFile, setNewCsvFile] = useState<File | null>(null);
  const [versionDiff, setVersionDiff] = useState<any>(null);
  const [diffErr, setDiffErr] = useState('');
  const [selectedTable, setSelectedTable] = useState<string>('');
  const [detail, setDetail] = useState<any>(null);
  const [dialect, setDialect] = useState<'hive_spark' | 'gaussdb_pg' | 'oracle_dm8' | 'duckdb'>('hive_spark');
  const [scheduler, setScheduler] = useState<'airflow' | 'dolphinscheduler'>('airflow');
  const [etlResult, setEtlResult] = useState<any>(null);
  const [synthResult, setSynthResult] = useState<any>(null);
  const [recs, setRecs] = useState<any>(null);
  const [sources, setSources] = useState<any[]>([]);
  const [impactQuery, setImpactQuery] = useState('');
  const [impactResult, setImpactResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const loadTables = async (q = search, rg = regime) => {
    const res = await apiGet<{ tables: any[]; summary: any }>(
      `/api/mapping-catalog/tables?search=${encodeURIComponent(q)}&regime=${encodeURIComponent(rg)}`
    );
    setSummary(res.summary);
    setTables(res.tables);
    if (res.summary?.mounted) {
      apiGet<{ sources: any[] }>('/api/mapping-catalog/sources').then((s) => setSources(s.sources));
    }
  };

  useEffect(() => {
    loadTables('', '');
  }, []);

  const handleMount = async () => {
    setLoading(true);
    setError('');
    setNotice('');
    try {
      await apiPost('/api/mapping-catalog/mount', { dir_path: dirPath });
      await loadTables('', '');
      setSearch('');
      setRegime('');
      setDetail(null);
      setEtlResult(null);
      setSynthResult(null);
      setRecs(null);
      setNotice('已挂载本地 IT-Mapping 目录并持久化配置至本地 SQLite，重启服务端后将自动恢复。');
      onRefreshAll();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectTable = async (tableName: string) => {
    setSelectedTable(tableName);
    setEtlResult(null);
    setSynthResult(null);
    setNotice('');
    const [d, r] = await Promise.all([
      apiGet(`/api/mapping-catalog/tables/${encodeURIComponent(tableName)}`),
      apiGet(`/api/mapping-catalog/tables/${encodeURIComponent(tableName)}/recommendations`),
    ]);
    setDetail(d);
    setRecs(r);
  };

  const handleGenEtl = async (d = dialect, sch = scheduler) => {
    if (!selectedTable) return;
    const res = await apiPost(
      `/api/mapping-catalog/tables/${encodeURIComponent(selectedTable)}/generate-etl?dialect=${d}&scheduler=${sch}`,
      {}
    );
    setEtlResult(res);
  };

  const handleSynthValidate = async () => {
    if (!selectedTable) return;
    const res = await apiPost(`/api/mapping-catalog/tables/${encodeURIComponent(selectedTable)}/synth-validate`, {});
    setSynthResult(res);
  };

  const handleAdopt = async (items: any[]) => {
    if (!selectedTable || items.length === 0) return;
    const res = await apiPost<any>(`/api/mapping-catalog/tables/${encodeURIComponent(selectedTable)}/adopt`, { items });
    setNotice(`已采纳 ${res.adopted_count} 条 AI 映射推荐并持久化！当前表覆盖率提升至 ${res.coverage_pct}% (${res.mapped_count}/${res.field_count})。`);
    await loadTables(search, regime);
    await handleSelectTable(selectedTable);
    onRefreshAll();
  };

  const handleRunImpact = async (q = impactQuery) => {
    if (!q.trim()) return;
    setImpactQuery(q);
    const res = await apiGet(`/api/mapping-catalog/impact?query=${encodeURIComponent(q)}`);
    setImpactResult(res);
  };

  const handleVersionDiff = async () => {
    if (!oldCsvFile || !newCsvFile) {
      setDiffErr('请同时选择旧版本与新版本 IT-Mapping CSV 文件。');
      return;
    }
    setDiffErr('');
    const fd = new FormData();
    fd.append('old_file', oldCsvFile);
    fd.append('new_file', newCsvFile);
    const res = await fetch('/api/mapping-catalog/diff-versions', { method: 'POST', body: fd });
    if (!res.ok) {
      setDiffErr(await res.text());
      return;
    }
    setVersionDiff(await res.json());
  };

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <Layers className="w-5 h-5 text-indigo-600" />
            企业级真实 IT-Mapping 资产目录引擎（v4.0 智能补全 · 影响反查 · 批量出包）
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            动态挂载本地生产级 RDM Mapping CSV、`代码目录.csv` 与 `DS字典映射.csv`；支持按制度批量导出 ETL 制品包、AI 智能补全缺失字段与 ODS 源表变更影响反查
          </p>
        </div>
        {summary?.mounted && (
          <a
            href={`/api/mapping-catalog/export-bundle.zip?regime=${encodeURIComponent(regime)}`}
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium flex items-center gap-1.5 shrink-0"
          >
            <Download className="w-3.5 h-3.5" />
            批量导出 {regime || '全量'} ETL 包 (.zip)
          </a>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
        <div className="flex gap-2">
          <input
            value={dirPath}
            onChange={(e) => setDirPath(e.target.value)}
            placeholder="/path/to/your/local/mappings（粘贴本机 IT-Mapping CSV 文件夹路径）"
            className="flex-1 text-xs font-mono border border-slate-200 rounded-lg px-3 py-2 bg-slate-50 focus:outline-none focus:border-indigo-500"
          />
          <button
            onClick={handleMount}
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer shrink-0"
          >
            <FolderOpen className="w-4 h-4" />
            {loading ? '正在解析目录...' : '挂载本地 Mapping 目录'}
          </button>
        </div>
        {error && <div className="text-xs text-rose-600">{error}</div>}
        {notice && <div className="text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 px-3 py-1.5 rounded-lg">{notice}</div>}

        {summary?.mounted && (
          <div className="grid grid-cols-2 md:grid-cols-6 gap-2.5 pt-2 border-t border-slate-100 text-xs">
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">RDM 业务表</div>
              <div className="text-lg font-bold text-slate-900 mt-0.5">{summary.total_tables} 张</div>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">已映射 / 总字段</div>
              <div className="text-lg font-bold text-indigo-700 mt-0.5">
                {summary.total_mapped_fields}/{summary.total_fields}
              </div>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">整体覆盖率</div>
              <div className="text-lg font-bold text-emerald-600 mt-0.5">{summary.overall_coverage_pct}%</div>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">监管码表</div>
              <div className="text-lg font-bold text-sky-700 mt-0.5">{summary.code_tables_loaded} 套</div>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">DS 字典映射</div>
              <div className="text-lg font-bold text-violet-700 mt-0.5">{summary.ds_dict_mappings_loaded ?? 0} 套</div>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">业务访谈</div>
              <div className="text-lg font-bold text-amber-600 mt-0.5">{summary.total_interviews} 场</div>
            </div>
          </div>
        )}
      </div>

      {summary?.mounted && (
        <>
          <div className="flex items-center gap-2 border-b border-slate-200 pb-2">
            <button
              onClick={() => setSubTab('catalog')}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-medium cursor-pointer ${
                subTab === 'catalog' ? 'bg-indigo-600 text-white' : 'bg-white text-slate-600 border border-slate-200'
              }`}
            >
              1. 资产库 & ETL / 码表造数
            </button>
            <button
              onClick={() => setSubTab('ai_fill')}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1 cursor-pointer ${
                subTab === 'ai_fill' ? 'bg-indigo-600 text-white' : 'bg-white text-slate-600 border border-slate-200'
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              2. AI 缺口智能补全推荐 {recs ? `(${recs.recommended_count})` : ''}
            </button>
            <button
              onClick={() => setSubTab('impact')}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1 cursor-pointer ${
                subTab === 'impact' ? 'bg-indigo-600 text-white' : 'bg-white text-slate-600 border border-slate-200'
              }`}
            >
              <Radar className="w-3.5 h-3.5" />
              3. ODS 源表变更影响反查
            </button>
            <button
              onClick={() => setSubTab('version_diff')}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-medium cursor-pointer ${
                subTab === 'version_diff' ? 'bg-indigo-600 text-white' : 'bg-white text-slate-600 border border-slate-200'
              }`}
            >
              4. 跨版本 Mapping CSV 比对
            </button>
          </div>

          {subTab === 'version_diff' ? (
            <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3 text-xs">
              <div className="font-semibold text-slate-800">上传新旧两版 IT-Mapping CSV，秒级识别新增/删除/加工逻辑变更字段</div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5 items-center">
                <input type="file" accept=".csv" onChange={(e) => setOldCsvFile(e.target.files?.[0] || null)} className="border border-slate-200 rounded px-2.5 py-1.5 bg-slate-50" />
                <input type="file" accept=".csv" onChange={(e) => setNewCsvFile(e.target.files?.[0] || null)} className="border border-slate-200 rounded px-2.5 py-1.5 bg-slate-50" />
                <button onClick={handleVersionDiff} className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-medium cursor-pointer">
                  执行双版本字段级 Diff
                </button>
              </div>
              {diffErr && <div className="text-rose-600">{diffErr}</div>}
              {versionDiff && (
                <div className="space-y-3 pt-2 border-t border-slate-100">
                  <div className="flex gap-3 font-semibold">
                    <span className="text-emerald-700">新增字段：{versionDiff.added_count}</span>
                    <span className="text-rose-700">删除字段：{versionDiff.removed_count}</span>
                    <span className="text-amber-700">修改字段：{versionDiff.modified_count}</span>
                  </div>
                  <pre className="text-xs font-sans whitespace-pre-wrap bg-slate-50 border border-slate-200 p-4 rounded-lg leading-6 text-slate-800">
                    {versionDiff.markdown_summary}
                  </pre>
                </div>
              )}
            </div>
          ) : subTab === 'impact' ? (
            <div className="space-y-4">
              <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
                <div className="flex gap-2">
                  <input
                    value={impactQuery}
                    onChange={(e) => setImpactQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleRunImpact()}
                    placeholder="输入上游 ODS/DWD 源表名或字段名（如 D_DEP_ACCT_DEPOSIT、CUST_NO）..."
                    className="flex-1 text-xs font-mono border border-slate-200 rounded-lg px-3 py-2"
                  />
                  <button
                    onClick={() => handleRunImpact()}
                    className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium cursor-pointer"
                  >
                    穿透影响分析
                  </button>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <span className="text-[11px] text-slate-400 self-center mr-1">高频上游源表：</span>
                  {sources.slice(0, 10).map((s) => (
                    <button
                      key={s.source_table}
                      onClick={() => handleRunImpact(s.source_table)}
                      className="px-2.5 py-1 rounded-md bg-slate-100 hover:bg-indigo-50 hover:text-indigo-700 text-[11px] font-mono text-slate-700 cursor-pointer"
                    >
                      {s.source_table} ({s.rdm_table_count}表/{s.field_refs}字段)
                    </button>
                  ))}
                </div>
              </div>

              {impactResult && (
                <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-bold text-slate-900">
                      源表/字段 <span className="font-mono text-indigo-700">{impactResult.query}</span> 影响评估：
                      波及 <span className="text-rose-600">{impactResult.impacted_rdm_count}</span> 张 RDM 表、
                      <span className="text-rose-600">{impactResult.total_field_matches}</span> 个下游字段
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {impactResult.impacted_regimes.map((rg: string) => (
                        <span key={rg} className="px-2 py-0.5 rounded-full bg-rose-100 text-rose-700 text-[11px] font-medium">
                          {rg}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="max-h-96 overflow-auto border border-slate-200 rounded-lg">
                    <table className="w-full text-[11px]">
                      <thead className="bg-slate-50 text-slate-500 sticky top-0 border-b border-slate-200">
                        <tr>
                          <th className="text-left py-2 px-2.5">受影响 RDM 表</th>
                          <th className="text-left py-2 px-2.5">RDM 字段</th>
                          <th className="text-left py-2 px-2.5">源表 / 源字段</th>
                          <th className="text-left py-2 px-2.5">下游涉及制度</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {impactResult.matches.map((m: any, idx: number) => (
                          <tr key={idx} className="hover:bg-slate-50">
                            <td className="py-1.5 px-2.5 font-semibold text-slate-800">{m.rdm_table}</td>
                            <td className="py-1.5 px-2.5 font-mono text-indigo-700">
                              {m.rdm_field} <span className="text-slate-500 font-sans">({m.rdm_field_cn})</span>
                            </td>
                            <td className="py-1.5 px-2.5 font-mono text-slate-600 max-w-xs truncate">
                              {m.source_table_en} · {m.source_field_en}
                            </td>
                            <td className="py-1.5 px-2.5 text-slate-600">{m.regimes.join(', ') || '-'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-center gap-2">
                <div className="relative">
                  <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
                  <input
                    value={search}
                    onChange={(e) => {
                      setSearch(e.target.value);
                      loadTables(e.target.value, regime);
                    }}
                    placeholder="搜索表名（如 存款/贷款/机构）..."
                    className="pl-8 pr-3 py-1.5 text-xs bg-white border border-slate-200 rounded-lg w-56"
                  />
                </div>
                <button
                  onClick={() => {
                    setRegime('');
                    loadTables(search, '');
                  }}
                  className={`px-2.5 py-1.5 rounded-lg text-xs border cursor-pointer ${
                    regime === '' ? 'bg-slate-900 text-white border-slate-900' : 'bg-white text-slate-600 border-slate-200'
                  }`}
                >
                  全部制度 ({summary.total_tables})
                </button>
                {Object.entries(summary.regime_matrix || {}).map(([rg, cnt]) => (
                  <button
                    key={rg}
                    onClick={() => {
                      setRegime(rg);
                      loadTables(search, rg);
                    }}
                    className={`px-2.5 py-1.5 rounded-lg text-xs border cursor-pointer ${
                      regime === rg ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                    }`}
                  >
                    {rg} ({String(cnt)})
                  </button>
                ))}
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                <div className="bg-white rounded-xl border border-slate-200 overflow-hidden flex flex-col max-h-[560px]">
                  <div className="px-3.5 py-2.5 bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-700">
                    RDM 业务表清单（{tables.length} 张）
                  </div>
                  <div className="overflow-y-auto divide-y divide-slate-100">
                    {tables.map((t) => (
                      <button
                        key={t.table_name}
                        onClick={() => handleSelectTable(t.table_name)}
                        className={`w-full text-left px-3.5 py-2.5 text-xs transition cursor-pointer ${
                          selectedTable === t.table_name ? 'bg-indigo-50 border-l-2 border-indigo-600' : 'hover:bg-slate-50'
                        }`}
                      >
                        <div className="flex items-center justify-between font-semibold text-slate-800">
                          <span className="truncate">{t.table_name}</span>
                          <span className="text-[11px] font-mono text-indigo-700 shrink-0 ml-2">
                            {t.mapped_count}/{t.field_count} ({t.coverage_pct}%)
                          </span>
                        </div>
                        <div className="w-full h-1.5 bg-slate-100 rounded-full mt-1.5 overflow-hidden">
                          <div
                            className={`h-full rounded-full ${t.coverage_pct >= 80 ? 'bg-emerald-500' : t.coverage_pct > 0 ? 'bg-indigo-500' : 'bg-slate-300'}`}
                            style={{ width: `${t.coverage_pct}%` }}
                          />
                        </div>
                      </button>
                    ))}
                  </div>
                </div>

                <div className="lg:col-span-2 space-y-4">
                  {!detail ? (
                    <div className="bg-white rounded-xl border border-slate-200 p-10 text-center text-xs text-slate-400">
                      请在左侧点击任意一张真实 RDM Mapping 表，即可查看字段映射、一键生成生产级 ETL、码表值域造数或 AI 智能补全缺失字段。
                    </div>
                  ) : subTab === 'ai_fill' ? (
                    <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3 text-xs">
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="font-bold text-sm text-slate-900">
                            《{detail.table_name}》AI 缺口智能补全推荐
                          </div>
                          <div className="text-[11px] text-slate-500 mt-0.5">
                            待补全字段：{recs?.unmapped_total ?? 0} 个 · AI 命中高置信度推荐：{recs?.recommended_count ?? 0} 个
                          </div>
                        </div>
                        {recs?.recommendations?.length > 0 && (
                          <button
                            onClick={() => handleAdopt(recs.recommendations)}
                            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
                          >
                            <Sparkles className="w-3.5 h-3.5" />
                            一键批量采纳全部 ({recs.recommendations.length})
                          </button>
                        )}
                      </div>

                      {recs?.recommendations?.length === 0 ? (
                        <div className="p-6 text-center text-slate-400 bg-slate-50 rounded-lg">
                          当前表暂无可自动补全的未映射字段（可能已 100% 完成映射，或缺少同类标杆表参考）。
                        </div>
                      ) : (
                        <div className="space-y-2 max-h-[460px] overflow-y-auto pr-1">
                          {recs?.recommendations?.map((r: any) => (
                            <div key={r.field_name} className="p-3 rounded-lg border border-slate-200 bg-slate-50/70 space-y-1.5">
                              <div className="flex items-center justify-between">
                                <span className="font-mono font-bold text-indigo-700">
                                  {r.field_name} <span className="font-sans text-slate-700 font-normal">({r.cn_name})</span>
                                </span>
                                <div className="flex items-center gap-2">
                                  <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 font-mono text-[10px]">
                                    置信度 {Math.round(r.confidence * 100)}%
                                  </span>
                                  <button
                                    onClick={() => handleAdopt([r])}
                                    className="px-2.5 py-1 rounded bg-indigo-600 hover:bg-indigo-700 text-white text-[11px] cursor-pointer"
                                  >
                                    采纳
                                  </button>
                                </div>
                              </div>
                              <div className="text-[11px] text-slate-500">推荐依据：{r.reason}</div>
                              <div className="text-[11px] font-mono bg-white p-2 rounded border border-slate-200 text-slate-800 break-all">
                                源表：{r.source_table_en || '-'} ｜ 源字段：{r.source_field_en || '-'} ｜ 逻辑：{r.transform_logic}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ) : (
                    <>
                      <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
                        <div className="flex items-center justify-between gap-2">
                          <div>
                            <div className="font-bold text-sm text-slate-900">{detail.table_name}</div>
                            <div className="text-[11px] text-slate-500 mt-0.5">
                              覆盖率 {detail.coverage_pct}% ({detail.mapped_count}/{detail.field_count}) · 涉及制度：{detail.regimes.join(' / ') || '通用'}
                            </div>
                          </div>
                          <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                            <select
                              value={dialect}
                              onChange={(e) => setDialect(e.target.value as any)}
                              className="border border-slate-200 rounded-lg px-2 py-1.5 text-[11px] bg-slate-50"
                            >
                              <option value="hive_spark">Hive/SparkSQL</option>
                              <option value="gaussdb_pg">GaussDB/PG</option>
                              <option value="oracle_dm8">Oracle/达梦DM8</option>
                              <option value="duckdb">DuckDB</option>
                            </select>
                            <select
                              value={scheduler}
                              onChange={(e) => setScheduler(e.target.value as any)}
                              className="border border-slate-200 rounded-lg px-2 py-1.5 text-[11px] bg-slate-50"
                            >
                              <option value="airflow">Airflow DAG</option>
                              <option value="dolphinscheduler">DolphinScheduler</option>
                            </select>
                            <button
                              onClick={() => handleGenEtl()}
                              className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1 cursor-pointer"
                            >
                              <DatabaseZap className="w-3.5 h-3.5" />
                              生成多方言 ETL
                            </button>
                            <button
                              onClick={handleSynthValidate}
                              className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium flex items-center gap-1 cursor-pointer"
                            >
                              <FlaskConical className="w-3.5 h-3.5" />
                              码表值域造数验证
                            </button>
                          </div>
                        </div>

                        <div className="max-h-60 overflow-auto border border-slate-200 rounded-lg">
                          <table className="w-full text-[11px]">
                            <thead className="bg-slate-50 text-slate-500 sticky top-0 border-b border-slate-200">
                              <tr>
                                <th className="text-left py-1.5 px-2.5">字段名</th>
                                <th className="text-left py-1.5 px-2.5">中文名</th>
                                <th className="text-left py-1.5 px-2.5">源字段 / 码表</th>
                                <th className="text-left py-1.5 px-2.5">加工逻辑</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                              {detail.fields.slice(0, 40).map((f: any, idx: number) => (
                                <tr key={idx} className={!f.is_mapped ? 'bg-amber-50/40' : ''}>
                                  <td className="py-1.5 px-2.5 font-mono font-semibold text-slate-800 whitespace-nowrap">
                                    {f.field_name} {f.is_pk && <span className="text-amber-600">PK</span>}
                                  </td>
                                  <td className="py-1.5 px-2.5 text-slate-700 whitespace-nowrap">{f.cn_name}</td>
                                  <td className="py-1.5 px-2.5 font-mono text-slate-500 max-w-[180px] truncate">
                                    {f.source_field_en || (f.code_table_id ? `码表:${f.code_table_id}` : '-')}
                                  </td>
                                  <td className="py-1.5 px-2.5 text-slate-700 max-w-[260px] truncate" title={f.transform_logic}>
                                    {f.transform_logic || <span className="text-amber-600">待访谈确认</span>}
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>

                      {etlResult && (
                        <div className="space-y-3">
                          <div className="bg-slate-950 rounded-xl border border-slate-800 p-4 text-slate-100 space-y-2">
                            <div className="flex items-center justify-between text-xs text-sky-400">
                              <span className="font-semibold">
                                生产级 ETL SQL ({etlResult.dialect_label || etlResult.dialect} · {etlResult.target_table})
                              </span>
                              <span>待补齐 TODO: {etlResult.todo_count} 项</span>
                            </div>
                            <pre className="text-[11px] font-mono text-emerald-300 overflow-auto max-h-56 bg-slate-900 p-3 rounded-lg">
                              {etlResult.sql_code}
                            </pre>
                          </div>
                          {etlResult.scheduler && (
                            <div className="bg-slate-950 rounded-xl border border-slate-800 p-4 text-slate-100 space-y-2">
                              <div className="text-xs text-amber-400 font-semibold">
                                配套调度编排脚本：{etlResult.scheduler.filename} ({etlResult.scheduler.engine})
                              </div>
                              <pre className="text-[11px] font-mono text-sky-200 overflow-auto max-h-48 bg-slate-900 p-3 rounded-lg">
                                {etlResult.scheduler.content}
                              </pre>
                            </div>
                          )}
                        </div>
                      )}

                      {synthResult && (
                        <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3 text-xs">
                          <div className="font-semibold text-slate-800">
                            DuckDB 建表与代码目录值域造数验证报告（生成 {synthResult.rows_generated} 条含边界异常样本）
                          </div>
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                            {synthResult.checks.map((c: any, idx: number) => (
                              <div key={idx} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between gap-2">
                                <span className="text-[11px] text-slate-700">{c.rule}</span>
                                {c.status === 'PASS' ? (
                                  <span className="text-emerald-700 bg-emerald-100 px-1.5 py-0.5 rounded-full text-[10px] flex items-center gap-0.5 shrink-0">
                                    <CheckCircle2 className="w-3 h-3" /> PASS
                                  </span>
                                ) : (
                                  <span className="text-rose-700 bg-rose-100 px-1.5 py-0.5 rounded-full text-[10px] flex items-center gap-0.5 shrink-0">
                                    <XCircle className="w-3 h-3" /> 检出 {c.failed_rows}
                                  </span>
                                )}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </div>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
