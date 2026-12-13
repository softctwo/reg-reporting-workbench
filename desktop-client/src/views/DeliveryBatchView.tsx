import { useEffect, useState } from 'react';
import {
  Upload,
  Download,
  Plus,
  FileClock,
  Search,
  CheckCircle2,
  X,
  Info,
  Activity,
  Link2,
  Microscope,
  Check,
} from 'lucide-react';
import { apiGet, apiPost } from '../api/client';

interface Props {
  refreshKey: number;
  onRefreshAll: () => void;
  onOpenAttribution: (issueKey: string) => void;
}

export function DeliveryBatchView({ refreshKey, onRefreshAll, onOpenAttribution }: Props) {
  const [batches, setBatches] = useState<any[]>([]);
  const [activeBatchId, setActiveBatchId] = useState<string>('BATCH-G01-V2');
  const [batch, setBatch] = useState<any>(null);
  const [subTab, setSubTab] = useState<'diffs' | 'summary' | 'rules' | 'retest' | 'acceptance'>('diffs');
  const [selectedItemId, setSelectedItemId] = useState<string>('IT-02');
  const [showDrawer, setShowDrawer] = useState(true);
  const [showNewModal, setShowNewModal] = useState(false);
  const [newName, setNewName] = useState('');
  const [newRegime, setNewRegime] = useState('1104');

  // Filters
  const [statusFilter, setStatusFilter] = useState('全部');
  const [searchText, setSearchText] = useState('');
  const [diffTypeFilter, setDiffTypeFilter] = useState('全部');
  const [onlyNewDiff, setOnlyNewDiff] = useState(false);

  const loadBatchList = async () => {
    const res = await apiGet<{ batches: any[] }>('/api/batches');
    setBatches(res.batches);
  };

  const loadBatchDetail = async (bid: string) => {
    const d = await apiGet<any>(`/api/batches/${bid}`);
    setBatch(d);
    if (d.items?.length > 0 && !d.items.some((x: any) => x.item_id === selectedItemId)) {
      const firstUnresolved = d.items.find((x: any) => x.status !== '已解决') || d.items[0];
      setSelectedItemId(firstUnresolved.item_id);
    }
  };

  useEffect(() => {
    loadBatchList();
    loadBatchDetail(activeBatchId);
  }, [activeBatchId, refreshKey]);

  const handleToggleItemStatus = async (item: any) => {
    const next = item.status === '已解决' ? '待处理' : '已解决';
    const updated = await apiPost<any>(`/api/batches/${activeBatchId}/items/${item.item_id}/status`, { status: next });
    setBatch(updated);
    loadBatchList();
    onRefreshAll();
  };

  const handleRetest = async () => {
    const updated = await apiPost<any>(`/api/batches/${activeBatchId}/retest`, {});
    setBatch(updated);
    loadBatchList();
    onRefreshAll();
  };

  const handleToggleAcceptance = async (checkId: string, checked: boolean) => {
    const updated = await apiPost<any>(`/api/batches/${activeBatchId}/acceptance/${checkId}`, { checked });
    setBatch(updated);
    loadBatchList();
  };

  const handleCreateBatch = async () => {
    if (!newName.trim()) return;
    const created = await apiPost<any>('/api/batches', {
      name: newName.trim(),
      regime: newRegime,
      report_period: '2026-12-31',
    });
    setNewName('');
    setShowNewModal(false);
    await loadBatchList();
    setActiveBatchId(created.batch_id);
  };

  if (!batch) return <div className="p-6 text-sm text-slate-500">正在加载交付批次核对台...</div>;

  const filteredItems = (batch.items || []).filter((it: any) => {
    if (statusFilter !== '全部' && it.status !== statusFilter) return false;
    if (diffTypeFilter !== '全部' && it.diff_type !== diffTypeFilter) return false;
    if (onlyNewDiff && !it.is_new_diff) return false;
    if (searchText.trim()) {
      const q = searchText.trim().toLowerCase();
      if (!it.code.toLowerCase().includes(q) && !it.name.toLowerCase().includes(q)) return false;
    }
    return true;
  });

  const selectedItem = (batch.items || []).find((it: any) => it.item_id === selectedItemId) || filteredItems[0];
  const m = batch.metrics;

  return (
    <div className="p-5 space-y-4 max-w-[1440px]">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <h1 className="text-lg font-bold text-slate-900">交付批次</h1>
          <div className="flex items-center gap-1.5">
            {batches.map((b) => (
              <button
                key={b.batch_id}
                onClick={() => setActiveBatchId(b.batch_id)}
                className={`px-2.5 py-1 rounded-md text-xs border transition cursor-pointer ${
                  activeBatchId === b.batch_id
                    ? 'bg-blue-50 border-blue-200 text-blue-700 font-semibold'
                    : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                {b.name}
              </button>
            ))}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setSubTab('retest')}
            className="px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-xs text-slate-700 flex items-center gap-1.5 cursor-pointer"
          >
            <FileClock className="w-3.5 h-3.5 text-slate-500" />
            批次记录
          </button>
          <button
            onClick={() => setShowNewModal((v) => !v)}
            className="px-3.5 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium flex items-center gap-1 cursor-pointer shadow-2xs"
          >
            <Plus className="w-3.5 h-3.5" />
            新建批次
          </button>
        </div>
      </div>

      {showNewModal && (
        <div className="bg-white rounded-xl border border-blue-200 p-3.5 flex flex-wrap items-center gap-2.5 text-xs shadow-xs">
          <input
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="输入新交付批次名称（如：G01 资产负债核对 V3）"
            className="flex-1 border border-slate-200 rounded-lg px-3 py-1.5 min-w-[240px]"
          />
          <select value={newRegime} onChange={(e) => setNewRegime(e.target.value)} className="border border-slate-200 rounded-lg px-2.5 py-1.5 bg-slate-50">
            <option value="1104">1104 监管报表</option>
            <option value="EAST 5.0">EAST 5.0 明细</option>
            <option value="人行金数">人行金融基础数据</option>
          </select>
          <button onClick={handleCreateBatch} className="px-4 py-1.5 rounded-lg bg-blue-600 text-white font-medium cursor-pointer">
            创建批次
          </button>
        </div>
      )}

      {/* Batch Summary Card */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4 shadow-2xs">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
          <div className="space-y-1.5">
            <div className="flex items-center gap-2.5">
              <span className="text-base font-bold text-slate-900">{batch.name}</span>
              <span
                className={`text-[11px] px-2 py-0.5 rounded font-medium ${
                  batch.status === '已验收'
                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    : 'bg-blue-50 text-blue-700 border border-blue-200'
                }`}
              >
                {batch.status}
              </span>
            </div>
            <div className="text-xs text-slate-500 flex flex-wrap items-center gap-x-3 gap-y-1">
              <span>报送口径：{batch.regime}</span>
              <span className="text-slate-300">|</span>
              <span>报送期间：{batch.report_period}</span>
              <span className="text-slate-300">|</span>
              <span>数据版本：{batch.version}</span>
              <span className="text-slate-300">|</span>
              <span>导入时间：{batch.imported_at}</span>
              <span className="text-slate-300">|</span>
              <span>负责人：{batch.owner}</span>
              <span className="text-slate-300">|</span>
              <span>复核人：{batch.reviewer}</span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleRetest}
              className="px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-xs font-medium text-slate-700 flex items-center gap-1.5 cursor-pointer"
            >
              <Upload className="w-3.5 h-3.5 text-slate-500" />
              导入复测
            </button>
            <a
              href="/api/delivery/full-kit.zip"
              className="px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-xs font-medium text-slate-700 flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5 text-slate-500" />
              导出交付包
            </a>
          </div>
        </div>

        {/* 5 KPI Metrics + Progress Bar */}
        <div className="grid grid-cols-2 md:grid-cols-6 gap-4 items-center">
          <div className="border-r border-slate-100 pr-3">
            <div className="text-xs text-slate-500">匹配项</div>
            <div className="text-2xl font-bold text-slate-900 mt-1 font-mono">{m.matched_count.toLocaleString()}</div>
          </div>
          <div className="border-r border-slate-100 pr-3">
            <div className="text-xs text-slate-500">不匹配项</div>
            <div className="text-2xl font-bold text-blue-600 mt-1 font-mono">{m.mismatched_count.toLocaleString()}</div>
          </div>
          <div className="border-r border-slate-100 pr-3">
            <div className="text-xs text-slate-500">已解决</div>
            <div className="text-2xl font-bold text-emerald-600 mt-1 font-mono">{m.resolved_count.toLocaleString()}</div>
          </div>
          <div className="border-r border-slate-100 pr-3">
            <div className="text-xs text-slate-500">新增差异</div>
            <div className="text-2xl font-bold text-blue-600 mt-1 font-mono">{m.new_diff_count}</div>
          </div>
          <div className="col-span-2 space-y-1.5">
            <div className="text-xs text-slate-500">差异解决率</div>
            <div className="flex items-center gap-3">
              <span className="text-xl font-bold text-slate-900 font-mono">{m.resolution_rate_pct}%</span>
              <span className="text-xs text-slate-400 font-mono">({m.resolved_count} / {m.mismatched_count})</span>
              <div className="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden">
                <div className="h-full bg-blue-600 rounded-full transition-all" style={{ width: `${m.resolution_rate_pct}%` }} />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 5 Sub-Tabs */}
      <div className="flex items-center gap-6 border-b border-slate-200 px-1 text-xs">
        {[
          { id: 'diffs', label: '差异明细' },
          { id: 'summary', label: '汇总核对' },
          { id: 'rules', label: '规则检查' },
          { id: 'retest', label: '复测变化' },
          { id: 'acceptance', label: '验收清单' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setSubTab(t.id as any)}
            className={`pb-2.5 font-medium border-b-2 transition cursor-pointer ${
              subTab === t.id
                ? 'border-blue-600 text-blue-600 font-semibold'
                : 'border-transparent text-slate-600 hover:text-slate-900'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Sub-Tab 1: 差异明细 (Master Table + Right Evidence Drawer) */}
      {subTab === 'diffs' && (
        <div className="space-y-3">
          {/* Multi-Filter Toolbar */}
          <div className="bg-white rounded-xl border border-slate-200 px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex flex-wrap items-center gap-2.5">
              <div className="flex items-center gap-1.5">
                <span className="text-slate-500">状态</span>
                <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="border border-slate-200 rounded-md px-2 py-1 bg-white">
                  <option value="全部">全部</option>
                  <option value="待处理">待处理</option>
                  <option value="已解决">已解决</option>
                </select>
              </div>
              <div className="flex items-center gap-1.5 relative">
                <span className="text-slate-500">科目/指标</span>
                <input
                  value={searchText}
                  onChange={(e) => setSearchText(e.target.value)}
                  placeholder="请输入科目、指标编码或名称"
                  className="border border-slate-200 rounded-md pl-2.5 pr-7 py-1 w-52"
                />
                <Search className="w-3.5 h-3.5 text-slate-400 absolute right-2" />
              </div>
              <div className="flex items-center gap-1.5">
                <span className="text-slate-500">差异类型</span>
                <select value={diffTypeFilter} onChange={(e) => setDiffTypeFilter(e.target.value)} className="border border-slate-200 rounded-md px-2 py-1 bg-white">
                  <option value="全部">全部</option>
                  <option value="金额不一致">金额不一致</option>
                  <option value="口径不一致">口径不一致</option>
                  <option value="匹配">匹配</option>
                </select>
              </div>
              <label className="flex items-center gap-1.5 text-slate-600 cursor-pointer ml-1">
                <input type="checkbox" checked={onlyNewDiff} onChange={(e) => setOnlyNewDiff(e.target.checked)} />
                仅看新增差异
              </label>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => {
                  setStatusFilter('全部');
                  setSearchText('');
                  setDiffTypeFilter('全部');
                  setOnlyNewDiff(false);
                }}
                className="px-3 py-1 rounded-md text-blue-600 hover:bg-blue-50 cursor-pointer"
              >
                重置
              </button>
              <a
                href={`/api/batches/${activeBatchId}/export.xlsx`}
                className="px-3 py-1 rounded-md border border-slate-200 hover:bg-slate-50 text-slate-700 flex items-center gap-1"
              >
                <Download className="w-3.5 h-3.5" /> 导出
              </a>
            </div>
          </div>

          {/* Master-Detail Split */}
          <div className="flex gap-3 items-start">
            <div className="flex-1 bg-white rounded-xl border border-slate-200 overflow-hidden min-w-0">
              <div className="px-4 py-2.5 border-b border-slate-100 flex items-center justify-between text-xs text-slate-500">
                <span>共 {filteredItems.length} 条记录 ｜ 已选 {selectedItem ? 1 : 0} 条</span>
                {!showDrawer && selectedItem && (
                  <button onClick={() => setShowDrawer(true)} className="text-blue-600 hover:underline cursor-pointer">
                    展开差异证据面板
                  </button>
                )}
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
                    <tr>
                      <th className="py-2.5 px-3 text-left w-10">序号</th>
                      <th className="py-2.5 px-3 text-left">科目/指标编码</th>
                      <th className="py-2.5 px-3 text-left">科目/指标名称</th>
                      <th className="py-2.5 px-3 text-right">报送值</th>
                      <th className="py-2.5 px-3 text-right">底稿值</th>
                      <th className="py-2.5 px-3 text-right">差异额</th>
                      <th className="py-2.5 px-3 text-right">差异率</th>
                      <th className="py-2.5 px-3 text-center">差异类型</th>
                      <th className="py-2.5 px-3 text-center">状态</th>
                      <th className="py-2.5 px-3 text-left">来源口径</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {filteredItems.map((it: any) => {
                      const isSel = selectedItem?.item_id === it.item_id;
                      return (
                        <tr
                          key={it.item_id}
                          onClick={() => {
                            setSelectedItemId(it.item_id);
                            setShowDrawer(true);
                          }}
                          className={`cursor-pointer transition ${isSel ? 'bg-blue-50/80' : 'hover:bg-slate-50'}`}
                        >
                          <td className="py-2.5 px-3 font-mono text-slate-500">{it.seq}</td>
                          <td className="py-2.5 px-3 font-mono font-semibold text-blue-700 whitespace-nowrap">{it.code}</td>
                          <td className="py-2.5 px-3 text-slate-900 font-medium max-w-[180px] truncate">{it.name}</td>
                          <td className="py-2.5 px-3 text-right font-mono text-slate-800">
                            {Number(it.reported_val).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                          </td>
                          <td className="py-2.5 px-3 text-right font-mono text-slate-600">
                            {Number(it.workpaper_val).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                          </td>
                          <td className={`py-2.5 px-3 text-right font-mono font-medium ${it.diff_amount !== 0 ? 'text-rose-600' : 'text-slate-500'}`}>
                            {Number(it.diff_amount).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
                          </td>
                          <td className="py-2.5 px-3 text-right font-mono text-slate-600">{it.diff_rate_pct.toFixed(2)}%</td>
                          <td className="py-2.5 px-3 text-center">
                            <span
                              className={`px-2 py-0.5 rounded text-[11px] whitespace-nowrap ${
                                it.diff_type === '匹配'
                                  ? 'bg-slate-100 text-slate-600'
                                  : 'bg-blue-50 text-blue-700 border border-blue-200/70'
                              }`}
                            >
                              {it.diff_type}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 text-center">
                            <span
                              className={`px-2 py-0.5 rounded text-[11px] whitespace-nowrap ${
                                it.status === '已解决'
                                  ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                  : 'bg-sky-50 text-sky-700 border border-sky-200'
                              }`}
                            >
                              {it.status}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 text-slate-500 whitespace-nowrap">{it.source_regime}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Right Evidence Drawer (差异证据) */}
            {showDrawer && selectedItem && (
              <div className="w-80 shrink-0 bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
                <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between">
                  <span className="font-bold text-sm text-slate-900">差异证据</span>
                  <button onClick={() => setShowDrawer(false)} className="text-slate-400 hover:text-slate-600 cursor-pointer">
                    <X className="w-4 h-4" />
                  </button>
                </div>

                <div className="p-4 space-y-4 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <div className="font-bold text-sm text-slate-900">
                      <span className="text-blue-600 font-mono mr-1.5">{selectedItem.code}</span>
                      {selectedItem.name}
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded text-[11px] shrink-0 ${
                        selectedItem.status === '已解决' ? 'bg-emerald-50 text-emerald-700' : 'bg-blue-50 text-blue-700'
                      }`}
                    >
                      {selectedItem.status}
                    </span>
                  </div>

                  {/* 值对比 */}
                  <div className="space-y-1.5">
                    <div className="font-semibold text-slate-700">值对比</div>
                    <div className="rounded-lg border border-slate-200 overflow-hidden">
                      <table className="w-full text-[11px]">
                        <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
                          <tr>
                            <th className="py-1.5 px-2.5 text-left">项</th>
                            <th className="py-1.5 px-2.5 text-right">金额</th>
                            <th className="py-1.5 px-2.5 text-right">差异</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 font-mono">
                          <tr>
                            <td className="py-1.5 px-2.5 font-sans text-slate-600">报送值 ({selectedItem.source_regime})</td>
                            <td className="py-1.5 px-2.5 text-right">{Number(selectedItem.reported_val).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</td>
                            <td className="py-1.5 px-2.5 text-right text-rose-600">{Number(selectedItem.diff_amount).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</td>
                          </tr>
                          <tr>
                            <td className="py-1.5 px-2.5 font-sans text-slate-600">底稿值 (核算)</td>
                            <td className="py-1.5 px-2.5 text-right">{Number(selectedItem.workpaper_val).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}</td>
                            <td className="py-1.5 px-2.5 text-right text-slate-400">—</td>
                          </tr>
                          <tr>
                            <td className="py-1.5 px-2.5 font-sans text-slate-600">差异率</td>
                            <td className="py-1.5 px-2.5 text-right">—</td>
                            <td className="py-1.5 px-2.5 text-right font-semibold">{selectedItem.diff_rate_pct.toFixed(2)}%</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  </div>

                  {/* 来源信息 */}
                  <div className="space-y-1.5">
                    <div className="font-semibold text-slate-700 flex items-center gap-1">
                      <Info className="w-3.5 h-3.5 text-slate-400" /> 来源信息
                    </div>
                    <div className="space-y-1 text-[11px] bg-slate-50 p-2.5 rounded-lg border border-slate-100">
                      <div><span className="text-slate-400">报送来源：</span><span className="text-blue-600">{selectedItem.report_source}</span></div>
                      <div><span className="text-slate-400">底稿来源：</span><span className="text-blue-600">{selectedItem.workpaper_source}</span></div>
                    </div>
                  </div>

                  {/* 差异诊断 */}
                  <div className="space-y-1.5">
                    <div className="font-semibold text-slate-700 flex items-center gap-1">
                      <Activity className="w-3.5 h-3.5 text-blue-600" /> 差异诊断
                    </div>
                    <div className="space-y-2 text-[11px] bg-slate-50 p-2.5 rounded-lg border border-slate-100 leading-relaxed">
                      <div>
                        <span className="px-1.5 py-0.5 rounded bg-blue-100 text-blue-700 font-medium mr-1.5">可能原因</span>
                        <span className="text-slate-700">{selectedItem.possible_cause}</span>
                      </div>
                      <div>
                        <span className="px-1.5 py-0.5 rounded bg-slate-200 text-slate-700 font-medium mr-1.5">处理建议</span>
                        <span className="text-slate-700">{selectedItem.suggestion}</span>
                      </div>
                    </div>
                  </div>

                  {/* 关联问题 */}
                  {selectedItem.linked_ticket && (
                    <div className="space-y-1.5">
                      <div className="font-semibold text-slate-700 flex items-center gap-1">
                        <Link2 className="w-3.5 h-3.5 text-slate-400" /> 关联问题
                      </div>
                      <div className="p-2.5 rounded-lg border border-slate-200 bg-white space-y-1">
                        <div className="flex items-center justify-between">
                          <span className="font-mono font-bold text-blue-600">{selectedItem.linked_ticket.id}</span>
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-blue-50 text-blue-700">{selectedItem.linked_ticket.status}</span>
                        </div>
                        <div className="text-slate-800 font-medium">{selectedItem.linked_ticket.title}</div>
                        <div className="text-[10px] text-slate-400">
                          创建人：{selectedItem.linked_ticket.owner} ｜ 更新：{selectedItem.linked_ticket.updated_at}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Quick Actions */}
                  <div className="flex gap-2 pt-1">
                    <button
                      onClick={() => handleToggleItemStatus(selectedItem)}
                      className={`flex-1 py-1.5 rounded-lg text-xs font-medium flex items-center justify-center gap-1 cursor-pointer ${
                        selectedItem.status === '已解决'
                          ? 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                          : 'bg-blue-600 text-white hover:bg-blue-700'
                      }`}
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      {selectedItem.status === '已解决' ? '重新打开' : '标记已解决'}
                    </button>
                    <button
                      onClick={() => onOpenAttribution(selectedItem.code.startsWith('LN') ? selectedItem.code : 'G01_205')}
                      className="px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 text-slate-700 flex items-center gap-1 cursor-pointer"
                    >
                      <Microscope className="w-3.5 h-3.5 text-blue-600" /> 归因
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Sub-Tab 2: 汇总核对 */}
      {subTab === 'summary' && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
            <div className="text-slate-500">本批次报送值合计</div>
            <div className="text-xl font-bold font-mono text-slate-900 mt-1">
              ¥{Number(batch.summary_totals.reported_sum).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
            </div>
          </div>
          <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
            <div className="text-slate-500">核算底稿值合计</div>
            <div className="text-xl font-bold font-mono text-slate-900 mt-1">
              ¥{Number(batch.summary_totals.workpaper_sum).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
            </div>
          </div>
          <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
            <div className="text-slate-500">净差额 (报送 - 底稿)</div>
            <div className="text-xl font-bold font-mono text-rose-600 mt-1">
              ¥{Number(batch.summary_totals.net_diff).toLocaleString('zh-CN', { minimumFractionDigits: 2 })}
            </div>
          </div>
        </div>
      )}

      {/* Sub-Tab 3: 规则检查 */}
      {subTab === 'rules' && (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-2.5 px-4 text-left">规则编号</th>
                <th className="py-2.5 px-4 text-left">规则名称</th>
                <th className="py-2.5 px-4 text-left">制度</th>
                <th className="py-2.5 px-4 text-center">结果</th>
                <th className="py-2.5 px-4 text-left">失败笔数</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(batch.rule_checks || []).map((r: any) => (
                <tr key={r.rule_id}>
                  <td className="py-2.5 px-4 font-mono font-semibold text-blue-700">{r.rule_id}</td>
                  <td className="py-2.5 px-4 text-slate-800">{r.rule_name}</td>
                  <td className="py-2.5 px-4 text-slate-500">{r.regime}</td>
                  <td className="py-2.5 px-4 text-center">
                    <span className={`px-2 py-0.5 rounded text-[11px] ${r.status === 'PASS' ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>
                      {r.status}
                    </span>
                  </td>
                  <td className="py-2.5 px-4 font-mono">{r.failed_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Sub-Tab 4: 复测变化 */}
      {subTab === 'retest' && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 text-xs">
          <div className="flex items-center justify-between">
            <span className="font-bold text-sm text-slate-900">版本复测演进记录</span>
            <button onClick={handleRetest} className="px-3 py-1.5 rounded-lg bg-blue-600 text-white font-medium cursor-pointer">
              + 导入新一轮复测
            </button>
          </div>
          <div className="space-y-2">
            {(batch.retest_history || []).map((h: any, idx: number) => (
              <div key={idx} className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between gap-4">
                <div>
                  <div className="font-bold text-slate-900">{h.version} <span className="font-normal text-slate-400 ml-2">{h.time}</span></div>
                  <div className="text-slate-600 mt-0.5">{h.note}</div>
                </div>
                <div className="flex gap-4 font-mono text-[11px] shrink-0">
                  <span>不匹配: <strong className="text-blue-600">{h.mismatched}</strong></span>
                  <span>已解决: <strong className="text-emerald-600">{h.resolved}</strong></span>
                  <span>新增: <strong className="text-rose-600">{h.new_diffs}</strong></span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Sub-Tab 5: 验收清单 */}
      {subTab === 'acceptance' && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 text-xs">
          <div className="font-bold text-sm text-slate-900">批次复核与上线验收清单（全部勾选自动变更为「已验收」）</div>
          <div className="space-y-2">
            {(batch.acceptance_checklist || []).map((ck: any) => (
              <label
                key={ck.id}
                className="flex items-center justify-between p-3 rounded-lg border border-slate-200 hover:bg-slate-50 cursor-pointer"
              >
                <div className="flex items-center gap-2.5">
                  <input
                    type="checkbox"
                    checked={ck.checked}
                    onChange={(e) => handleToggleAcceptance(ck.id, e.target.checked)}
                    className="w-4 h-4 accent-blue-600"
                  />
                  <span className={ck.checked ? 'line-through text-slate-400' : 'text-slate-800 font-medium'}>
                    {ck.title}
                  </span>
                </div>
                <span className="text-slate-400 flex items-center gap-1">
                  {ck.checked && <Check className="w-3.5 h-3.5 text-emerald-600" />}
                  责任人：{ck.owner}
                </span>
              </label>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
