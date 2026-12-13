import { useEffect, useMemo, useState } from 'react';
import { Search, ArrowRight, Bot, RotateCcw, PackageCheck, X } from 'lucide-react';
import type { AgentSpec, ModuleId } from '../types';

export interface CommandItem {
  id: string;
  label: string;
  category: '页面导航' | 'AI 智能体' | '快捷运维';
  hint?: string;
  action: () => void;
}

interface Props {
  open: boolean;
  onClose: () => void;
  agents: AgentSpec[];
  onNavigate: (mod: ModuleId) => void;
  onRunAgent: (agentId: string) => void;
  onResetSandbox: () => void;
}

const NAV_COMMANDS: Array<{ id: ModuleId; label: string; hint: string }> = [
  { id: 'core_productivity', label: 'AI 实施五大核心生产力中心 (v60)', hint: '访谈抽Mapping / 发文规则治理 / 五维差异定性 / 补录台账 / 资产复用 / 6大文档工厂' },
  { id: 'delivery_batch', label: '交付批次核对台 (V2)', hint: 'G01 差异明细与证据抽屉' },
  { id: 'reg_analytics_ops', label: '监管深度分析与报送运营中心 (v13-v32)', hint: '大额暴露 / LCR / DDL / 回执建单 / 高层PPT' },
  { id: 'specialized_eng', label: '专题监管与工程治理中心 (v33-v52)', hint: '新CAR RWA / LPR / 二代征信 / SQL血缘 / UAT签收 / 智能巡检' },
  { id: 'expert_toolkit', label: '专家实施工具箱 (7合1)', hint: '代码字典 / 总分核对 / 报送日历 / SQL规范' },
  { id: 'overview', label: '项目总览驾驶舱', hint: '交付就绪度与 8 合 1 交付包' },
  { id: 'workflow_dag', label: '端到端 DAG 编排流水线', hint: '12 节点 Policy-to-Deploy' },
  { id: 'enterprise_mappings', label: '企业级 Mapping 资产库', hint: 'RDM 资产目录与 AI 映射' },
  { id: 'wbs_planner', label: 'AI 排期与 WBS 甘特图', hint: '实施里程碑与工期评估' },
  { id: 'sql_console', label: '沙箱 SQL 探查台', hint: 'NL2SQL & 只读脱敏查询' },
  { id: 'ticket_board', label: '多项目与缺陷工单看板', hint: '自愈工单闭环' },
  { id: 'packet_db', label: '报送报文出包 & DB探活', hint: 'EAST 5.0 / 1104 XML / 反向体检' },
  { id: 'deploy_ops', label: '一键部署 & AI SSH远程', hint: 'HITL 签批与故障演练' },
];

export function CommandPalette({
  open,
  onClose,
  agents,
  onNavigate,
  onRunAgent,
  onResetSandbox,
}: Props) {
  const [query, setQuery] = useState('');

  useEffect(() => {
    if (!open) setQuery('');
  }, [open]);

  const items = useMemo<CommandItem[]>(() => {
    const list: CommandItem[] = [
      ...NAV_COMMANDS.map((n) => ({
        id: `nav-${n.id}`,
        label: n.label,
        category: '页面导航' as const,
        hint: n.hint,
        action: () => {
          onNavigate(n.id);
          onClose();
        },
      })),
      ...agents.map((a) => ({
        id: `agent-${a.id}`,
        label: `运行 ${a.name} (${a.id})`,
        category: 'AI 智能体' as const,
        hint: a.phase_label,
        action: () => {
          onRunAgent(a.id);
          onClose();
        },
      })),
      {
        id: 'ops-reset-sandbox',
        label: '一键重置沙箱演示数据 (v31)',
        category: '快捷运维',
        hint: '恢复 DuckDB 5 个预设缺陷与初始状态',
        action: () => {
          onResetSandbox();
          onClose();
        },
      },
      {
        id: 'ops-download-kit',
        label: '下载 8 合 1 项目全套交付包 (.zip)',
        category: '快捷运维',
        hint: '/api/delivery/full-kit.zip',
        action: () => {
          window.open('/api/delivery/full-kit.zip', '_blank');
          onClose();
        },
      },
      {
        id: 'ops-download-6docs',
        label: '下载 6 合 1 核心实施文档打包 (.zip)',
        category: '快捷运维',
        hint: '/api/core-prod/docs/bundle.zip',
        action: () => {
          window.open('/api/core-prod/docs/bundle.zip', '_blank');
          onClose();
        },
      },
      {
        id: 'ops-download-ultimate',
        label: '下载终极 19 件套结项交付大礼包 (.zip)',
        category: '快捷运维',
        hint: '10 Word + 3 Excel + 2 SQL + 2 Markdown + 2 JSON',
        action: () => {
          window.open('/api/core-prod/ultimate-delivery-pack.zip', '_blank');
          onClose();
        },
      },
      {
        id: 'ops-download-golive',
        label: '下载《投产上线总评与移交档案.docx》',
        category: '快捷运维',
        hint: '/api/core-prod/go-live-dossier.docx',
        action: () => {
          window.open('/api/core-prod/go-live-dossier.docx', '_blank');
          onClose();
        },
      },
    ];
    const q = query.trim().toLowerCase();
    if (!q) return list;
    return list.filter(
      (it) =>
        it.label.toLowerCase().includes(q) ||
        (it.hint || '').toLowerCase().includes(q) ||
        it.category.toLowerCase().includes(q)
    );
  }, [agents, query, onNavigate, onRunAgent, onResetSandbox, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-[1px] flex items-start justify-center pt-20 px-4"
      onClick={onClose}
      role="dialog"
      aria-label="全局快捷命令面板"
    >
      <div
        className="w-full max-w-xl bg-white rounded-xl shadow-2xl border border-slate-200 overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 px-4 py-3 border-b border-slate-200">
          <Search className="w-4 h-4 text-blue-600 shrink-0" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="输入模块名、Agent 编号或快捷操作（如：大额暴露、重置沙箱、07_attribution）..."
            className="flex-1 text-sm text-slate-800 placeholder-slate-400 focus:outline-none"
          />
          <button
            onClick={onClose}
            className="p-1 rounded hover:bg-slate-100 text-slate-400 hover:text-slate-600 cursor-pointer"
            aria-label="关闭命令面板"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-96 overflow-y-auto divide-y divide-slate-100">
          {items.length === 0 ? (
            <div className="py-8 text-center text-xs text-slate-400">未匹配到相关命令或模块</div>
          ) : (
            items.slice(0, 14).map((it) => (
              <button
                key={it.id}
                onClick={it.action}
                className="w-full flex items-center justify-between px-4 py-2.5 text-left hover:bg-blue-50/70 transition cursor-pointer"
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  {it.category === 'AI 智能体' ? (
                    <Bot className="w-4 h-4 text-indigo-500 shrink-0" />
                  ) : it.id === 'ops-reset-sandbox' ? (
                    <RotateCcw className="w-4 h-4 text-amber-500 shrink-0" />
                  ) : it.category === '快捷运维' ? (
                    <PackageCheck className="w-4 h-4 text-emerald-600 shrink-0" />
                  ) : (
                    <ArrowRight className="w-4 h-4 text-blue-500 shrink-0" />
                  )}
                  <div className="truncate">
                    <div className="text-xs font-medium text-slate-800 truncate">{it.label}</div>
                    {it.hint && <div className="text-[11px] text-slate-400 truncate">{it.hint}</div>}
                  </div>
                </div>
                <span className="text-[10px] px-2 py-0.5 rounded bg-slate-100 text-slate-500 shrink-0 ml-2">
                  {it.category}
                </span>
              </button>
            ))
          )}
        </div>

        <div className="px-4 py-2 bg-slate-50 border-t border-slate-200 flex items-center justify-between text-[11px] text-slate-400">
          <span>快捷键：Cmd+K / Ctrl+K 打开 · ESC 关闭</span>
          <span>RegPilot SDD v78.0</span>
        </div>
      </div>
    </div>
  );
}
