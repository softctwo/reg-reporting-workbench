import { useEffect, useState } from 'react';
import { FolderOpen, Search, DatabaseZap, FlaskConical, CheckCircle2, XCircle, Layers } from 'lucide-react';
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
  const [selectedTable, setSelectedTable] = useState<string>('');
  const [detail, setDetail] = useState<any>(null);
  const [etlResult, setEtlResult] = useState<any>(null);
  const [synthResult, setSynthResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const loadTables = async (q = search, rg = regime) => {
    const res = await apiGet<{ tables: any[]; summary: any }>(
      `/api/mapping-catalog/tables?search=${encodeURIComponent(q)}&regime=${encodeURIComponent(rg)}`
    );
    setSummary(res.summary);
    setTables(res.tables);
  };

  useEffect(() => {
    loadTables('', '');
  }, []);

  const handleMount = async () => {
    setLoading(true);
    setError('');
    try {
      await apiPost('/api/mapping-catalog/mount', { dir_path: dirPath });
      await loadTables('', '');
      setSearch('');
      setRegime('');
      setDetail(null);
      setEtlResult(null);
      setSynthResult(null);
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
    const d = await apiGet(`/api/mapping-catalog/tables/${encodeURIComponent(tableName)}`);
    setDetail(d);
  };

  const handleGenEtl = async () => {
    if (!selectedTable) return;
    const res = await apiPost(`/api/mapping-catalog/tables/${encodeURIComponent(selectedTable)}/generate-etl`, {});
    setEtlResult(res);
  };

  const handleSynthValidate = async () => {
    if (!selectedTable) return;
    const res = await apiPost(`/api/mapping-catalog/tables/${encodeURIComponent(selectedTable)}/synth-validate`, {});
    setSynthResult(res);
  };

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div>
        <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
          <Layers className="w-5 h-5 text-indigo-600" />
          企业级真实 IT-Mapping 资产目录引擎（本地挂载 · 隐私不出本机）
        </h2>
        <p className="text-xs text-slate-500 mt-0.5">
          兼容银行生产级 17~19 列 RDM Mapping CSV、`代码目录.csv` 码表与 `预约访谈*.csv`；秒级解析全行百张模型表并一键生成生产级 ETL 与值域造数验证
        </p>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
        <div className="flex gap-2">
          <input
            value={dirPath}
            onChange={(e) => setDirPath(e.target.value)}
            placeholder="输入本地 IT-Mapping CSV 目录绝对路径..."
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

        {summary?.mounted && (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3 pt-2 border-t border-slate-100 text-xs">
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">已解析 RDM 业务表</div>
              <div className="text-xl font-bold text-slate-900 mt-0.5">{summary.total_tables} 张</div>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">总字段 / 已映射</div>
              <div className="text-xl font-bold text-indigo-700 mt-0.5">
                {summary.total_mapped_fields} / {summary.total_fields}
              </div>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">整体映射覆盖率</div>
              <div className="text-xl font-bold text-emerald-600 mt-0.5">{summary.overall_coverage_pct}%</div>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">监管码表字典</div>
              <div className="text-xl font-bold text-sky-700 mt-0.5">{summary.code_tables_loaded} 套</div>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
              <div className="text-slate-500">业务调研访谈</div>
              <div className="text-xl font-bold text-amber-600 mt-0.5">{summary.total_interviews} 场</div>
            </div>
          </div>
        )}
      </div>

      {summary?.mounted && (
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
            <div className="bg-white rounded-xl border border-slate-200 overflow-hidden flex flex-col max-h-[540px]">
              <div className="px-3.5 py-2.5 bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-700">
                RDM 业务表清单（{tables.length} 张，按已映射字段数降序）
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
                  请在左侧点击任意一张真实 RDM Mapping 表（推荐：<strong>存款账户信息表</strong>、<strong>机构表</strong>、<strong>对公客户补充信息表</strong>）查看字段映射并一键生成生产级 ETL 与值域造数验证。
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
                      <div className="flex items-center gap-2 shrink-0">
                        <button
                          onClick={handleGenEtl}
                          className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1 cursor-pointer"
                        >
                          <DatabaseZap className="w-3.5 h-3.5" />
                          生成生产级 ETL SQL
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
                    <div className="bg-slate-950 rounded-xl border border-slate-800 p-4 text-slate-100 space-y-2">
                      <div className="flex items-center justify-between text-xs text-sky-400">
                        <span className="font-semibold">AI 自动生成生产级 ETL SQL ({etlResult.target_table})</span>
                        <span>待补齐 TODO: {etlResult.todo_count} 项</span>
                      </div>
                      <pre className="text-[11px] font-mono text-emerald-300 overflow-auto max-h-64 bg-slate-900 p-3 rounded-lg">
                        {etlResult.sql_code}
                      </pre>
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
    </div>
  );
}
