import { useCallback, useEffect, useState } from 'react';
import { apiGet, apiPost, setApiAuthToken, setApiWorkspaceContext, streamSse } from './api/client';
import type { AgentSpec, CopilotEvent, HealthStatus, HitlRequest, ModuleId } from './types';
import { TopBar } from './components/TopBar';
import { SidebarNav } from './components/SidebarNav';
import { CopilotPanel } from './components/CopilotPanel';
import { SpecBrowserModal } from './components/SpecBrowserModal';
import { LlmSettingsModal } from './components/LlmSettingsModal';
import { CommandPalette } from './components/CommandPalette';
import { AuthAndJobsModal } from './components/AuthAndJobsModal';
import { OverviewView } from './views/OverviewView';
import { DeliveryBatchView } from './views/DeliveryBatchView';
import { WorkflowDagView } from './views/WorkflowDagView';
import { EnterpriseMappingView } from './views/EnterpriseMappingView';
import { SqlConsoleView } from './views/SqlConsoleView';
import { TicketBoardView } from './views/TicketBoardView';
import { PacketAndDbView } from './views/PacketAndDbView';
import { WbsPlannerView } from './views/WbsPlannerView';
import { ExpertToolkitView } from './views/ExpertToolkitView';
import { RegAnalyticsAndOpsView } from './views/RegAnalyticsAndOpsView';
import { SpecializedAndEngView } from './views/SpecializedAndEngView';
import { CoreProductivityView } from './views/CoreProductivityView';
import { PolicyView } from './views/PolicyView';
import { MetadataView } from './views/MetadataView';
import { EtlMappingView } from './views/EtlMappingView';
import { QualityTestView } from './views/QualityTestView';
import { InitHistCompareView } from './views/InitHistCompareView';
import { DetailReconcileView } from './views/DetailReconcileView';
import { AttributionView } from './views/AttributionView';
import { ComplianceView } from './views/ComplianceView';
import { CrossRegimeView } from './views/CrossRegimeView';
import { DeliveryDocsView } from './views/DeliveryDocsView';
import { WeeklyReportView } from './views/WeeklyReportView';
import { DeployOpsView } from './views/DeployOpsView';
import { BranchPortalView } from './views/BranchPortalView';

export default function App() {
  const [activeModule, setActiveModule] = useState<ModuleId>('core_productivity');
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [agents, setAgents] = useState<AgentSpec[]>([]);
  const [domainYamls, setDomainYamls] = useState<Record<string, string>>({});
  const [hitlRequests, setHitlRequests] = useState<HitlRequest[]>([]);
  const [events, setEvents] = useState<CopilotEvent[]>([]);
  const [runningAgent, setRunningAgent] = useState(false);
  const [copilotOpen, setCopilotOpen] = useState(true);
  const [specModalOpen, setSpecModalOpen] = useState(false);
  const [llmModalOpen, setLlmModalOpen] = useState(false);
  const [cmdPaletteOpen, setCmdPaletteOpen] = useState(false);
  const [authJobsOpen, setAuthJobsOpen] = useState(false);
  const [authUser, setAuthUser] = useState<{ username: string; role: string; display_name: string } | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [attributionIssueKey, setAttributionIssueKey] = useState('LN20260009');
  const [activeRole, setActiveRole] = useState('PMO');
  const [activeProjectId, setActiveProjectId] = useState('default');
  const [portalParams, setPortalParams] = useState<{ ledgerId: string; token: string } | null>(() => {
    if (typeof window === 'undefined') return null;
    const sp = new URLSearchParams(window.location.search);
    const lid = sp.get('branch_portal');
    const tok = sp.get('token');
    return lid && tok ? { ledgerId: lid, token: tok } : null;
  });

  useEffect(() => {
    setApiWorkspaceContext(activeProjectId, activeRole);
    setRefreshKey((k) => k + 1);
  }, [activeProjectId, activeRole]);

  const refreshGlobal = useCallback(async () => {
    try {
      const [h, sp, hitl] = await Promise.all([
        apiGet<HealthStatus>('/api/health'),
        apiGet<{ agents: AgentSpec[]; domain: Record<string, string> }>('/api/specs'),
        apiGet<{ requests: HitlRequest[] }>('/api/hitl/requests'),
      ]);
      setHealth(h);
      setAgents(sp.agents);
      setDomainYamls(sp.domain);
      setHitlRequests(hitl.requests);
      setRefreshKey((k) => k + 1);
    } catch (e) {
      console.error('Failed to connect to server sandbox:', e);
    }
  }, []);

  useEffect(() => {
    refreshGlobal();
  }, [refreshGlobal]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCmdPaletteOpen((v) => !v);
      } else if (e.key === 'Escape') {
        setCmdPaletteOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  const handleResetSandbox = async () => {
    try {
      await apiPost('/api/sandbox/reset', {});
      appendEvent({
        type: 'result',
        title: '沙箱演示环境已重置 (v31)',
        content: 'DuckDB 三层数仓、5 个预设缺陷与审计状态已恢复初始演示快照。',
      });
      await refreshGlobal();
    } catch (e: any) {
      appendEvent({ type: 'error', content: `沙箱重置失败：${e.message}` });
    }
  };

  const appendEvent = (evt: Omit<CopilotEvent, 'id' | 'timestamp'>) => {
    setEvents((prev) => [
      ...prev,
      {
        ...evt,
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        timestamp: new Date().toLocaleTimeString('zh-CN', { hour12: false }),
      },
    ]);
  };

  const handleRunAgent = async (agentId: string, payload?: Record<string, unknown>) => {
    setCopilotOpen(true);
    setRunningAgent(true);
    try {
      await streamSse(`/api/agents/${agentId}/run`, payload || {}, (evt) => {
        if (evt.event === 'thought') {
          appendEvent({
            type: 'thought',
            agent_id: evt.agent_id,
            agent_name: evt.agent_name,
            content: evt.content,
          });
        } else if (evt.event === 'tool_call') {
          appendEvent({
            type: 'tool_call',
            content: `${evt.tool}(${JSON.stringify(evt.args || {})})`,
          });
        } else if (evt.event === 'hitl_required') {
          appendEvent({
            type: 'hitl_required',
            content: `${evt.request.title} [${evt.request.id}] — 请在上方待签批队列审批`,
          });
          refreshGlobal();
        } else if (evt.event === 'result') {
          appendEvent({
            type: 'result',
            title: `${agentId} · 沙箱分析结论`,
            content: evt.conclusion,
          });
        }
      });
      await refreshGlobal();
    } catch (e: any) {
      appendEvent({ type: 'error', content: `执行失败：${e.message}` });
    } finally {
      setRunningAgent(false);
    }
  };

  const handleHitlDecision = async (req: HitlRequest, approved: boolean) => {
    try {
      await apiPost(`/api/hitl/${req.id}/decision`, {
        approved,
        reviewer: '桌面办公端用户',
        reviewer_role: activeRole,
        comment: approved ? `角色 ${activeRole} 确认放行` : `角色 ${activeRole} 驳回执行`,
      });
      appendEvent({
        type: 'result',
        title: `HITL 签批完成 [${req.id}]`,
        content: approved
          ? `已由【${activeRole}】批准【${req.title}】并签发一次性沙箱执行令牌，请点击主工作区绿色“立即执行”按钮完成操作。`
          : `已驳回【${req.title}】，操作已记录至不可篡改审计账本。`,
      });
      await refreshGlobal();
    } catch (e: any) {
      appendEvent({
        type: 'hitl_required',
        content: `RBAC 权限拒绝：${e.message}`,
      });
    }
  };

  const handleOpenAttribution = (issueKey: string) => {
    setAttributionIssueKey(issueKey);
    setActiveModule('attribution');
  };

  const pendingHitlCount = hitlRequests.filter((r) => r.status === 'PENDING').length;

  if (portalParams) {
    return (
      <BranchPortalView
        ledgerId={portalParams.ledgerId}
        token={portalParams.token}
        onExit={() => {
          setPortalParams(null);
          window.history.replaceState({}, '', window.location.pathname);
          refreshGlobal();
        }}
      />
    );
  }

  return (
    <div className="h-screen w-screen flex flex-col overflow-hidden bg-slate-50">
      <TopBar
        health={health}
        pendingHitlCount={pendingHitlCount}
        activeRole={activeRole}
        onChangeRole={setActiveRole}
        activeProjectId={activeProjectId}
        onChangeProject={setActiveProjectId}
        copilotOpen={copilotOpen}
        onToggleCopilot={() => setCopilotOpen((v) => !v)}
        onOpenSpecs={() => setSpecModalOpen(true)}
        onOpenLlmSettings={() => setLlmModalOpen(true)}
        onOpenCommandPalette={() => setCmdPaletteOpen(true)}
        onResetSandbox={handleResetSandbox}
        onOpenAuthJobs={() => setAuthJobsOpen(true)}
        authUsername={authUser?.username}
      />

      <div className="flex-1 flex overflow-hidden">
        <SidebarNav active={activeModule} onSelect={setActiveModule} />

        <main className="flex-1 overflow-y-auto bg-slate-50/70">
          {activeModule === 'core_productivity' && (
            <CoreProductivityView refreshKey={refreshKey} onRunAgent={handleRunAgent} />
          )}
          {activeModule === 'overview' && (
            <OverviewView refreshKey={refreshKey} onNavigate={setActiveModule} onRunAgent={handleRunAgent} />
          )}
          {activeModule === 'delivery_batch' && (
            <DeliveryBatchView
              refreshKey={refreshKey}
              onRefreshAll={refreshGlobal}
              onOpenAttribution={handleOpenAttribution}
            />
          )}
          {activeModule === 'workflow_dag' && <WorkflowDagView onRefreshAll={refreshGlobal} />}
          {activeModule === 'enterprise_mappings' && <EnterpriseMappingView onRefreshAll={refreshGlobal} />}
          {activeModule === 'wbs_planner' && <WbsPlannerView refreshKey={refreshKey} />}
          {activeModule === 'expert_toolkit' && <ExpertToolkitView />}
          {activeModule === 'reg_analytics_ops' && <RegAnalyticsAndOpsView refreshKey={refreshKey} />}
          {activeModule === 'specialized_eng' && <SpecializedAndEngView refreshKey={refreshKey} />}
          {activeModule === 'ticket_board' && <TicketBoardView refreshKey={refreshKey} onRefreshAll={refreshGlobal} />}
          {activeModule === 'packet_db' && <PacketAndDbView refreshKey={refreshKey} />}
          {activeModule === 'sql_console' && <SqlConsoleView />}
          {activeModule === 'policy' && <PolicyView onRunAgent={handleRunAgent} />}
          {activeModule === 'metadata' && <MetadataView onRunAgent={handleRunAgent} />}
          {activeModule === 'etl' && (
            <EtlMappingView
              refreshKey={refreshKey}
              hitlRequests={hitlRequests}
              onRefreshAll={refreshGlobal}
              onRunAgent={handleRunAgent}
            />
          )}
          {activeModule === 'quality' && (
            <QualityTestView
              refreshKey={refreshKey}
              onRunAgent={handleRunAgent}
              onOpenAttribution={handleOpenAttribution}
            />
          )}
          {activeModule === 'init_hist' && (
            <InitHistCompareView
              refreshKey={refreshKey}
              onRunAgent={handleRunAgent}
              onOpenAttribution={handleOpenAttribution}
            />
          )}
          {activeModule === 'detail_diff' && (
            <DetailReconcileView
              refreshKey={refreshKey}
              onRunAgent={handleRunAgent}
              onOpenAttribution={handleOpenAttribution}
            />
          )}
          {activeModule === 'attribution' && (
            <AttributionView initialIssueKey={attributionIssueKey} onRunAgent={handleRunAgent} />
          )}
          {activeModule === 'compliance' && (
            <ComplianceView refreshKey={refreshKey} onRunAgent={handleRunAgent} />
          )}
          {activeModule === 'cross_regime' && (
            <CrossRegimeView refreshKey={refreshKey} onRunAgent={handleRunAgent} />
          )}
          {activeModule === 'delivery_docs' && (
            <DeliveryDocsView refreshKey={refreshKey} onRunAgent={handleRunAgent} />
          )}
          {activeModule === 'weekly_report' && (
            <WeeklyReportView refreshKey={refreshKey} onRunAgent={handleRunAgent} />
          )}
          {activeModule === 'deploy_ops' && (
            <DeployOpsView
              refreshKey={refreshKey}
              hitlRequests={hitlRequests}
              onRefreshAll={refreshGlobal}
              onRunAgent={handleRunAgent}
            />
          )}
        </main>

        {copilotOpen && (
          <CopilotPanel
            agents={agents}
            events={events}
            hitlRequests={hitlRequests}
            running={runningAgent}
            onRunAgent={handleRunAgent}
            onHitlDecision={handleHitlDecision}
            onClearEvents={() => setEvents([])}
          />
        )}
      </div>

      <SpecBrowserModal
        open={specModalOpen}
        onClose={() => setSpecModalOpen(false)}
        agents={agents}
        domainYamls={domainYamls}
      />
      <LlmSettingsModal
        open={llmModalOpen}
        onClose={() => setLlmModalOpen(false)}
        llm={health?.llm}
        onSaved={refreshGlobal}
      />
      <CommandPalette
        open={cmdPaletteOpen}
        onClose={() => setCmdPaletteOpen(false)}
        agents={agents}
        onNavigate={setActiveModule}
        onRunAgent={handleRunAgent}
        onResetSandbox={handleResetSandbox}
      />
      <AuthAndJobsModal
        open={authJobsOpen}
        onClose={() => setAuthJobsOpen(false)}
        authUser={authUser}
        onLoginSuccess={(token, user) => {
          setApiAuthToken(token);
          setAuthUser(user);
          setActiveRole(user.role);
        }}
        onLogout={() => {
          setApiAuthToken('');
          setAuthUser(null);
        }}
      />
    </div>
  );
}
