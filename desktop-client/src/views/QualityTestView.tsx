import { useEffect, useState } from 'react';
import { CheckCircle2, XCircle, Sparkles, Microscope, Plus, Trash2, Kanban } from 'lucide-react';
import { apiGet, apiPost } from '../api/client';

interface Props {
  refreshKey: number;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
  onOpenAttribution: (issueKey: string) => void;
}

export function QualityTestView({ refreshKey, onRunAgent, onOpenAttribution }: Props) {
  const [data, setData] = useState<any>(null);
  const [rules, setRules] = useState<any[]>([]);
  const [showStudio, setShowStudio] = useState(false);
  const [ruleName, setRuleName] = useState('');
  const [ruleRegime, setRuleRegime] = useState('1104 / EAST 5.0');
  const [ruleSql, setRuleSql] = useState('SELECT loan_id FROM rdm_loan_detail WHERE principal_bal > 15000000');
  const [toast, setToast] = useState('');

  const loadAll = () => {
    apiGet('/api/sandbox/quality-tests').then(setData);
    apiGet<{ rules: any[] }>('/api/rules').then((r) => setRules(r.rules));
  };

  useEffect(() => {
    loadAll();
  }, [refreshKey]);

  const handleAddRule = async () => {
    if (!ruleName.trim() || !ruleSql.trim()) return;
    setToast('');
    try {
      await apiPost('/api/rules', { rule_name: ruleName, regime: ruleRegime, table: 'rdm_loan_detail', sql: ruleSql });
      setRuleName('');
      setToast('已新增自定义 SQL 检核规则并实时计入沙箱测试通过率！');
      loadAll();
    } catch (e: any) {
      setToast(`规则校验失败：${e.message}`);
    }
  };

  const handleDeleteRule = async (ruleId: string) => {
    await fetch(`/api/rules/${ruleId}`, { method: 'DELETE' });
    loadAll();
  };

  const handleCreateTicket = async (c: any) => {
    const res = await apiPost<any>('/api/tickets', {
      title: `[${c.rule_id}] ${c.rule_name}（失败 ${c.failed_count} 笔）`,
      category: '质量测试缺陷',
      severity: 'HIGH',
      owner: '李敏(数据实施顾问)',
      ref_key: c.sample_keys?.[0] || c.rule_id,
    });
    setToast(
      res.ticket?.already_exists
        ? `工单 ${res.ticket.id} 已存在（自动防重），可在「多项目与缺陷工单看板」跟踪。`
        : `已一键创建缺陷工单 ${res.ticket.id} 并同步至看板与项目周报！`
    );
  };

  if (!data) return <div className="p-6 text-sm text-slate-500">运行 DuckDB 监管数据检核规则...</div>;

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-slate-900">04 监管数据质量测试工作区</h2>
          <p className="text-xs text-slate-500 mt-0.5">实时在服务端数仓沙箱执行主键唯一、非空值域、总分勾稽与业务逻辑检核，点击失败样本一键穿透归因</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowStudio((v) => !v)}
            className="px-3.5 py-2 rounded-lg bg-white hover:bg-slate-50 border border-slate-300 text-slate-700 text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5 text-indigo-600" />
            自定义 SQL 规则工作室 ({rules.length})
          </button>
          <button
            onClick={() => onRunAgent('04_reg_data_tester')}
            className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5" />
            调用 04 数据测试 Agent
          </button>
        </div>
      </div>

      {toast && (
        <div className="p-2.5 rounded-lg bg-indigo-50 border border-indigo-200 text-indigo-900 text-xs">{toast}</div>
      )}

      {showStudio && (
        <div className="bg-white rounded-xl border border-indigo-200 p-4 space-y-3 text-xs">
          <div className="font-semibold text-indigo-900">动态 SQL 监管检核规则工作室（返回违规行即为 FAIL，仅限只读 SELECT）</div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
            <input
              value={ruleName}
              onChange={(e) => setRuleName(e.target.value)}
              placeholder="规则名称（如：单笔超1500万大额贷款关注）"
              className="border border-slate-200 rounded-md px-2.5 py-1.5 md:col-span-2"
            />
            <input
              value={ruleRegime}
              onChange={(e) => setRuleRegime(e.target.value)}
              placeholder="适用制度"
              className="border border-slate-200 rounded-md px-2.5 py-1.5"
            />
          </div>
          <textarea
            value={ruleSql}
            onChange={(e) => setRuleSql(e.target.value)}
            rows={2}
            className="w-full font-mono border border-slate-200 rounded-md p-2 bg-slate-50"
          />
          <div className="flex items-center justify-between">
            <div className="flex flex-wrap gap-1.5">
              {rules.map((r) => (
                <span key={r.rule_id} className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                  {r.rule_id}: {r.rule_name}
                  <button onClick={() => handleDeleteRule(r.rule_id)} className="text-rose-500 hover:text-rose-700 cursor-pointer">
                    <Trash2 className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>
            <button onClick={handleAddRule} className="px-3.5 py-1.5 rounded bg-indigo-600 hover:bg-indigo-700 text-white font-medium cursor-pointer shrink-0">
              保存并实时执行
            </button>
          </div>
        </div>
      )}

      <div className="grid grid-cols-3 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500">检核规则总数</div>
          <div className="text-2xl font-bold text-slate-900 mt-1">{data.total_rules}</div>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500">当前通过率</div>
          <div className={`text-2xl font-bold mt-1 ${data.pass_rate_pct === 100 ? 'text-emerald-600' : 'text-amber-600'}`}>
            {data.pass_rate_pct}%
          </div>
        </div>
        <div className="bg-white p-4 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500">失败规则数</div>
          <div className={`text-2xl font-bold mt-1 ${data.failed_rules === 0 ? 'text-emerald-600' : 'text-rose-600'}`}>
            {data.failed_rules}
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <table className="w-full text-xs">
          <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
            <tr>
              <th className="text-left py-2.5 px-3">规则编号</th>
              <th className="text-left py-2.5 px-3">制度 / 目标表</th>
              <th className="text-left py-2.5 px-3">检核规则名称</th>
              <th className="text-left py-2.5 px-3">类别</th>
              <th className="text-left py-2.5 px-3">结果</th>
              <th className="text-left py-2.5 px-3">失败样本 / 操作</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.checks.map((c: any) => (
              <tr key={c.rule_id} className="hover:bg-slate-50">
                <td className="py-2.5 px-3 font-mono font-semibold text-slate-800">{c.rule_id}</td>
                <td className="py-2.5 px-3">
                  <span className="font-medium text-slate-700">{c.regime}</span>
                  <div className="text-[11px] font-mono text-slate-400">{c.table}</div>
                </td>
                <td className="py-2.5 px-3 text-slate-800">{c.rule_name}</td>
                <td className="py-2.5 px-3 text-slate-500">{c.category}</td>
                <td className="py-2.5 px-3">
                  {c.status === 'PASS' ? (
                    <span className="inline-flex items-center gap-1 text-emerald-700 bg-emerald-100 px-2 py-0.5 rounded-full">
                      <CheckCircle2 className="w-3 h-3" /> 通过
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-rose-700 bg-rose-100 px-2 py-0.5 rounded-full">
                      <XCircle className="w-3 h-3" /> 失败 ({c.failed_count}笔)
                    </span>
                  )}
                </td>
                <td className="py-2.5 px-3">
                  {c.sample_keys?.length > 0 ? (
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => onOpenAttribution(c.sample_keys[0])}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 cursor-pointer"
                      >
                        <Microscope className="w-3 h-3" />
                        归因 ({c.sample_keys.join(', ')})
                      </button>
                      <button
                        onClick={() => handleCreateTicket(c)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 cursor-pointer"
                      >
                        <Kanban className="w-3 h-3" /> 转工单
                      </button>
                    </div>
                  ) : (
                    <span className="text-slate-400">{c.detail || '全部符合规范'}</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
