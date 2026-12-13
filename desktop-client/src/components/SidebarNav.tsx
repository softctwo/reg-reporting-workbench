import { useState } from 'react';
import {
  LayoutDashboard,
  GitBranch,
  Terminal,
  Layers,
  Kanban,
  CalendarRange,
  PackageCheck,
  FileText,
  Network,
  DatabaseZap,
  ClipboardCheck,
  GitCompareArrows,
  TableProperties,
  Microscope,
  ShieldAlert,
  Scale,
  FileSpreadsheet,
  CalendarClock,
  TerminalSquare,
  Activity,
  Landmark,
  Sparkles,
  ChevronDown,
  ChevronRight,
} from 'lucide-react';
import type { ModuleId } from '../types';

interface NavItem {
  id: ModuleId;
  label: string;
  agentBadge?: string;
  icon: React.ComponentType<{ className?: string }>;
}

interface NavGroup {
  title: string;
  items: NavItem[];
}

const PRIMARY_GROUPS: NavGroup[] = [
  {
    title: '核心工作区（6 大旗舰模块）',
    items: [
      { id: 'core_productivity', label: 'AI 实施五大核心中心', agentBadge: '2.0', icon: Sparkles },
      { id: 'delivery_batch', label: '交付批次核对台', agentBadge: 'V2', icon: PackageCheck },
      { id: 'specialized_eng', label: '专题监管与工程治理', agentBadge: 'PRO', icon: Landmark },
      { id: 'reg_analytics_ops', label: '监管分析与运营中心', agentBadge: 'OPS', icon: Activity },
      { id: 'enterprise_mappings', label: '企业级 Mapping 资产库', agentBadge: 'RDM', icon: Layers },
      { id: 'packet_db', label: '报送报文出包 & DB探活', agentBadge: 'PKT', icon: PackageCheck },
      { id: 'deploy_ops', label: '一键部署 & AI SSH远程', agentBadge: 'SSH', icon: TerminalSquare },
    ],
  },
  {
    title: '协同与探查',
    items: [
      { id: 'overview', label: '项目总览驾驶舱', icon: LayoutDashboard },
      { id: 'workflow_dag', label: '端到端 DAG 编排流水线', agentBadge: 'DAG', icon: GitBranch },
      { id: 'ticket_board', label: '多项目与缺陷工单看板', agentBadge: 'PMO', icon: Kanban },
      { id: 'sql_console', label: '沙箱 SQL 探查台', agentBadge: 'SQL', icon: Terminal },
      { id: 'expert_toolkit', label: '专家实施工具箱 (7合1)', agentBadge: '7in1', icon: ClipboardCheck },
      { id: 'wbs_planner', label: 'AI 排期与 WBS 甘特图', agentBadge: 'WBS', icon: CalendarRange },
    ],
  },
];

const LEGACY_AGENT_ITEMS: NavItem[] = [
  { id: 'policy', label: '监管发文解读', agentBadge: '01', icon: FileText },
  { id: 'metadata', label: '元数据业务分析与血缘', agentBadge: '02', icon: Network },
  { id: 'etl', label: 'IT-Mapping & ETL造数', agentBadge: '03', icon: DatabaseZap },
  { id: 'quality', label: '监管数据质量测试', agentBadge: '04', icon: ClipboardCheck },
  { id: 'init_hist', label: '初始化与历史报表比对', agentBadge: '05', icon: GitCompareArrows },
  { id: 'detail_diff', label: '明细数据比对分析', agentBadge: '06', icon: TableProperties },
  { id: 'attribution', label: '数据问题归因穿透', agentBadge: '07', icon: Microscope },
  { id: 'compliance', label: '监管数据合规分析', agentBadge: '08', icon: ShieldAlert },
  { id: 'cross_regime', label: '跨监管制度校验', agentBadge: '09', icon: Scale },
  { id: 'delivery_docs', label: '项目交付文档生成', agentBadge: '10', icon: FileSpreadsheet },
  { id: 'weekly_report', label: '项目周报生成', agentBadge: '11', icon: CalendarClock },
];

interface Props {
  active: ModuleId;
  onSelect: (id: ModuleId) => void;
}

export function SidebarNav({ active, onSelect }: Props) {
  const [showLegacy, setShowLegacy] = useState(false);

  const renderItem = (item: NavItem) => {
    const Icon = item.icon;
    const isActive = active === item.id;
    return (
      <button
        key={item.id}
        onClick={() => onSelect(item.id)}
        className={`w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-[13px] transition cursor-pointer ${
          isActive
            ? 'bg-blue-50 text-blue-600 font-semibold border border-blue-100'
            : 'text-slate-700 hover:bg-slate-100'
        }`}
      >
        <span className="flex items-center gap-2 truncate">
          <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-blue-600' : 'text-slate-400'}`} />
          <span className="truncate">{item.label}</span>
        </span>
        {item.agentBadge && (
          <span
            className={`text-[10px] px-1.5 py-0.5 rounded font-mono ${
              isActive ? 'bg-blue-100 text-blue-700' : 'bg-slate-100 text-slate-500'
            }`}
          >
            {item.agentBadge}
          </span>
        )}
      </button>
    );
  };

  return (
    <aside className="w-60 bg-white border-r border-slate-200 flex flex-col shrink-0 overflow-y-auto select-none">
      <div className="p-3 space-y-4">
        {PRIMARY_GROUPS.map((group) => (
          <div key={group.title}>
            <div className="px-2.5 mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              {group.title}
            </div>
            <div className="space-y-0.5">{group.items.map(renderItem)}</div>
          </div>
        ))}

        <div className="pt-2 border-t border-slate-100">
          <button
            onClick={() => setShowLegacy((v) => !v)}
            className="w-full flex items-center justify-between px-2.5 py-1.5 text-[11px] font-semibold text-slate-500 hover:text-slate-800 cursor-pointer"
          >
            <span>经典单点 Agent 工具 ({LEGACY_AGENT_ITEMS.length})</span>
            {showLegacy ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
          </button>
          {showLegacy && <div className="space-y-0.5 mt-1">{LEGACY_AGENT_ITEMS.map(renderItem)}</div>}
        </div>
      </div>
    </aside>
  );
}
