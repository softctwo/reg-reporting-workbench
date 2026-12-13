import { BarChart3, FileCode2, Cpu, PanelRightClose, PanelRightOpen, UserCheck, FileDown, Search, RotateCcw, ShieldCheck } from 'lucide-react';
import type { HealthStatus } from '../types';

interface Props {
  health: HealthStatus | null;
  pendingHitlCount: number;
  activeRole?: string;
  onChangeRole?: (role: string) => void;
  activeProjectId?: string;
  onChangeProject?: (projectId: string) => void;
  copilotOpen: boolean;
  onToggleCopilot: () => void;
  onOpenSpecs: () => void;
  onOpenLlmSettings: () => void;
  onOpenCommandPalette?: () => void;
  onResetSandbox?: () => void;
  onOpenAuthJobs?: () => void;
  authUsername?: string;
}

export function TopBar({
  health,
  pendingHitlCount,
  activeRole = 'PMO',
  onChangeRole,
  activeProjectId = 'default',
  onChangeProject,
  copilotOpen,
  onToggleCopilot,
  onOpenSpecs,
  onOpenLlmSettings,
  onOpenCommandPalette,
  onResetSandbox,
  onOpenAuthJobs,
  authUsername,
}: Props) {
  return (
    <header className="h-13 bg-white text-slate-800 border-b border-slate-200 px-4 flex items-center justify-between select-none shrink-0">
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-blue-600 text-white flex items-center justify-center shadow-2xs">
            <BarChart3 className="w-4 h-4" />
          </div>
          <span className="font-bold text-[15px] tracking-tight text-slate-900">RegPilot</span>
        </div>
        <span className="text-slate-300">|</span>
        <span className="text-sm font-medium text-slate-700">监管报送项目工作台</span>
        <span className="text-[11px] px-1.5 py-0.5 rounded bg-blue-600 text-white font-semibold">
          SDD v120.0 · 2.0 GA
        </span>
        <div className="hidden lg:flex items-center gap-1.5 ml-2 text-xs text-slate-500">
          <span>项目空间：</span>
          <select
            aria-label="项目隔离空间切换"
            value={activeProjectId}
            onChange={(e) => onChangeProject?.(e.target.value)}
            className="px-2 py-1 rounded-md border border-slate-200 bg-slate-50/70 text-slate-800 font-medium text-xs focus:outline-none focus:border-blue-500 cursor-pointer"
          >
            <option value="default">2026年Q4 1104 / EAST 5.0 主项目（默认空间）</option>
            <option value="jiangnan_rcb">江南农村商业银行 · 监管报送隔离空间</option>
            <option value="suzhou_bank">苏州银行 · 1104/EAST5 隔离空间</option>
          </select>
        </div>
      </div>

      <div className="flex items-center gap-2 text-xs">
        <div className="hidden xl:flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-50 border border-slate-200 text-slate-600">
          <span
            className={`w-2 h-2 rounded-full ${health?.status === 'ok' ? 'bg-emerald-500' : 'bg-rose-400'}`}
          />
          <span>
            {health?.status === 'ok'
              ? `沙箱在线 · ${health.agents_loaded} Agents`
              : '连接中...'}
          </span>
        </div>

        <button
          onClick={onOpenCommandPalette}
          className="hidden lg:flex items-center gap-1.5 px-2.5 py-1.5 rounded-md bg-slate-50 hover:bg-slate-100 border border-slate-200 text-slate-600 transition cursor-pointer"
          title="全局快捷命令面板 (Cmd+K)"
        >
          <Search className="w-3.5 h-3.5 text-slate-400" />
          <span>快捷搜索</span>
          <kbd className="px-1 py-0.2 rounded bg-white border border-slate-200 text-[10px] font-mono text-slate-500">
            ⌘K
          </kbd>
        </button>

        <button
          onClick={onResetSandbox}
          className="hidden xl:flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-white hover:bg-amber-50 border border-slate-200 hover:border-amber-300 text-slate-700 transition cursor-pointer"
          title="一键重置沙箱演示数据 (v31)"
        >
          <RotateCcw className="w-3.5 h-3.5 text-amber-600" />
          <span>重置沙箱</span>
        </button>

        <button
          onClick={onOpenSpecs}
          className="flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 transition cursor-pointer"
          title="查看 SDD 13个Agent YAML 契约规范"
        >
          <FileCode2 className="w-3.5 h-3.5 text-blue-600" />
          <span>SDD 规范契约</span>
        </button>

        <button
          onClick={onOpenLlmSettings}
          className="hidden md:flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 transition cursor-pointer"
          title="配置双模推理引擎"
        >
          <Cpu className="w-3.5 h-3.5 text-amber-500" />
          <span>{health?.llm.mode === 'openai_compatible' ? health.llm.model : '内置引擎'}</span>
        </button>

        <a
          href="/api/core-prod/ultimate-delivery-pack.zip"
          className="hidden 2xl:flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-blue-50 hover:bg-blue-100 border border-blue-200 text-blue-700 font-medium transition"
          title="一键下载终极 19 件套项目结项交付大礼包 (.zip)"
        >
          <FileDown className="w-3.5 h-3.5 text-blue-600" />
          <span>19件套交付包</span>
        </a>

        <a
          href="/api/audit/export?format=docx"
          className="hidden xl:flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 transition"
          title="导出 SHA-256 哈希链审计证据报告 (.docx)"
        >
          <FileDown className="w-3.5 h-3.5 text-emerald-600" />
          <span>审计报告</span>
        </a>

        <button
          onClick={onOpenAuthJobs}
          className="flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-emerald-800 font-medium transition cursor-pointer"
          title="金融等保 JWT 登录、异步任务队列与 SQLite 热备中心 (v101-v105)"
        >
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
          <span>{authUsername ? `JWT:${authUsername}` : '等保/任务'}</span>
        </button>

        <div className="flex items-center gap-1 px-2 py-1 rounded-md bg-slate-50 border border-slate-200">
          <UserCheck className="w-3.5 h-3.5 text-blue-600" />
          <select
            value={activeRole}
            onChange={(e) => onChangeRole?.(e.target.value)}
            aria-label="RBAC角色切换"
            className="bg-transparent text-slate-800 text-xs font-medium focus:outline-none cursor-pointer"
          >
            <option value="PMO">张楠 · PMO</option>
            <option value="BANK_APPROVER">李媛 · 科技审批</option>
            <option value="ETL_DEV">张伟 · ETL研发</option>
            <option value="QA_TESTER">王强 · QA测试</option>
          </select>
        </div>

        <button
          onClick={onToggleCopilot}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white transition cursor-pointer"
        >
          {copilotOpen ? <PanelRightClose className="w-3.5 h-3.5" /> : <PanelRightOpen className="w-3.5 h-3.5" />}
          <span>办公智能体</span>
          {pendingHitlCount > 0 && (
            <span className="ml-0.5 px-1.5 rounded-full bg-rose-500 text-[10px] font-bold">
              {pendingHitlCount}
            </span>
          )}
        </button>
      </div>
    </header>
  );
}
