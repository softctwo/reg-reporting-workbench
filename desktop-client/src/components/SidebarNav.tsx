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

const NAV_GROUPS: NavGroup[] = [
  {
    title: '项目总览与编排',
    items: [
      { id: 'core_productivity', label: 'AI 实施五大核心中心', agentBadge: 'AI', icon: Sparkles },
      { id: 'overview', label: '项目总览驾驶舱', icon: LayoutDashboard },
      { id: 'delivery_batch', label: '交付批次核对台', agentBadge: 'V2', icon: PackageCheck },
      { id: 'workflow_dag', label: '端到端 DAG 编排流水线', agentBadge: 'DAG', icon: GitBranch },
      { id: 'enterprise_mappings', label: '企业级 Mapping 资产库', agentBadge: 'RDM', icon: Layers },
      { id: 'wbs_planner', label: 'AI 排期与 WBS 甘特图', agentBadge: 'WBS', icon: CalendarRange },
      { id: 'expert_toolkit', label: '专家实施工具箱 (7合1)', agentBadge: 'PRO', icon: ClipboardCheck },
      { id: 'reg_analytics_ops', label: '监管分析与运营中心', agentBadge: 'v32', icon: Activity },
      { id: 'specialized_eng', label: '专题监管与工程治理', agentBadge: 'v52', icon: Landmark },
      { id: 'ticket_board', label: '多项目与缺陷工单看板', agentBadge: 'PMO', icon: Kanban },
      { id: 'sql_console', label: '沙箱 SQL 探查台', agentBadge: 'SQL', icon: Terminal },
    ],
  },
  {
    title: '01 需求与业务分析',
    items: [
      { id: 'policy', label: '监管发文解读', agentBadge: '01', icon: FileText },
      { id: 'metadata', label: '元数据业务分析与血缘', agentBadge: '02', icon: Network },
    ],
  },
  {
    title: '02 研发与数据测试',
    items: [
      { id: 'etl', label: 'IT-Mapping & ETL造数', agentBadge: '03', icon: DatabaseZap },
      { id: 'quality', label: '监管数据质量测试', agentBadge: '04', icon: ClipboardCheck },
    ],
  },
  {
    title: '03 比对归因与合规',
    items: [
      { id: 'init_hist', label: '初始化与历史报表比对', agentBadge: '05', icon: GitCompareArrows },
      { id: 'detail_diff', label: '明细数据比对分析', agentBadge: '06', icon: TableProperties },
      { id: 'attribution', label: '数据问题归因穿透', agentBadge: '07', icon: Microscope },
      { id: 'compliance', label: '监管数据合规分析', agentBadge: '08', icon: ShieldAlert },
      { id: 'cross_regime', label: '跨监管制度校验', agentBadge: '09', icon: Scale },
    ],
  },
  {
    title: '04 交付与部署运维',
    items: [
      { id: 'delivery_docs', label: '项目交付文档生成', agentBadge: '10', icon: FileSpreadsheet },
      { id: 'weekly_report', label: '项目周报生成', agentBadge: '11', icon: CalendarClock },
      { id: 'packet_db', label: '报送报文出包 & DB探活', agentBadge: 'PKT', icon: PackageCheck },
      { id: 'deploy_ops', label: '一键部署 & AI SSH远程', agentBadge: '12/13', icon: TerminalSquare },
    ],
  },
];

interface Props {
  active: ModuleId;
  onSelect: (id: ModuleId) => void;
}

export function SidebarNav({ active, onSelect }: Props) {
  return (
    <aside className="w-60 bg-white border-r border-slate-200 flex flex-col shrink-0 overflow-y-auto select-none">
      <div className="p-3 space-y-4">
        {NAV_GROUPS.map((group) => (
          <div key={group.title}>
            <div className="px-2.5 mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              {group.title}
            </div>
            <div className="space-y-0.5">
              {group.items.map((item) => {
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
                          isActive ? 'bg-indigo-100 text-indigo-700' : 'bg-slate-100 text-slate-500'
                        }`}
                      >
                        A{item.agentBadge}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>
      <div className="mt-auto p-3 border-t border-slate-100 text-[11px] text-slate-400 bg-slate-50/70">
        <div>架构：桌面办公端 ↔ 服务端沙箱</div>
        <div>模式：SDD 契约驱动 · 13 Agents</div>
      </div>
    </aside>
  );
}
