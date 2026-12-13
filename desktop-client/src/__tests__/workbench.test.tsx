import { describe, expect, it, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { TopBar } from '../components/TopBar';
import { SidebarNav } from '../components/SidebarNav';
import { SpecBrowserModal } from '../components/SpecBrowserModal';
import { LineageSvgGraph } from '../components/LineageSvgGraph';
import { CommandPalette } from '../components/CommandPalette';
import { CoreProductivityView } from '../views/CoreProductivityView';

describe('RegPilot Desktop Workbench Components', () => {
  it('renders TopBar with sandbox health, SDD v83.0 badge and RBAC switcher', () => {
    const onOpenSpecs = vi.fn();
    const onChangeRole = vi.fn();
    render(
      <TopBar
        health={{
          status: 'ok',
          sandbox_plane: 'DuckDB',
          agents_loaded: 13,
          hosts_online: 3,
          table_counts: {},
          llm: { mode: 'builtin_domain', base_url: '', model: 'builtin', has_api_key: false },
        }}
        pendingHitlCount={2}
        activeRole="PMO"
        onChangeRole={onChangeRole}
        copilotOpen={true}
        onToggleCopilot={vi.fn()}
        onOpenSpecs={onOpenSpecs}
        onOpenLlmSettings={vi.fn()}
      />
    );
    expect(screen.getByText(/SDD v83.0/)).toBeTruthy();
    expect(screen.getByText(/13 Agents/)).toBeTruthy();
    fireEvent.click(screen.getByText('SDD 规范契约'));
    expect(onOpenSpecs).toHaveBeenCalledTimes(1);
    fireEvent.change(screen.getByLabelText('RBAC角色切换'), { target: { value: 'BANK_APPROVER' } });
    expect(onChangeRole).toHaveBeenCalledWith('BANK_APPROVER');
  });

  it('navigates across all core lifecycle modules in SidebarNav', () => {
    const onSelect = vi.fn();
    render(<SidebarNav active="overview" onSelect={onSelect} />);
    fireEvent.click(screen.getByText('企业级 Mapping 资产库'));
    expect(onSelect).toHaveBeenCalledWith('enterprise_mappings');
    fireEvent.click(screen.getByText('报送报文出包 & DB探活'));
    expect(onSelect).toHaveBeenCalledWith('packet_db');
    fireEvent.click(screen.getByText('专题监管与工程治理'));
    expect(onSelect).toHaveBeenCalledWith('specialized_eng');
    fireEvent.click(screen.getByText('AI 实施五大核心中心'));
    expect(onSelect).toHaveBeenCalledWith('core_productivity');
  });

  it('displays raw YAML spec inside SpecBrowserModal', () => {
    render(
      <SpecBrowserModal
        open={true}
        onClose={vi.fn()}
        agents={[
          {
            id: '01_policy_interpreter',
            name: '监管发文解读 Agent',
            group: 'analysis',
            phase_label: '01',
            version: '1.0.0',
            hitl_required: false,
            hitl_action_type: null,
            description: 'desc',
            system_prompt: 'prompt',
            input_schema: {},
            output_schema: {},
            bound_tools: [],
            raw_yaml: 'id: "01_policy_interpreter"\nversion: "1.0.0"',
          },
        ]}
        domainYamls={{ 'metadata_schema.yaml': 'version: "1.0.0"' }}
      />
    );
    expect(screen.getByText(/SDD 规范契约浏览器/)).toBeTruthy();
    expect(screen.getAllByText(/01_policy_interpreter/).length).toBeGreaterThanOrEqual(2);
  });

  it('renders interactive SVG LineageSvgGraph and navigates on node click', () => {
    const onNavigate = vi.fn();
    render(
      <LineageSvgGraph
        tableCounts={{ ods_core_loan_acct: 20, rdm_loan_detail: 20, rpt_east5_xdjj: 20 }}
        onNavigate={onNavigate}
      />
    );
    fireEvent.click(screen.getByText('rdm_loan_detail'));
    expect(onNavigate).toHaveBeenCalledWith('etl');
  });

  it('filters and triggers commands in v30 CommandPalette', () => {
    const onNavigate = vi.fn();
    const onResetSandbox = vi.fn();
    render(
      <CommandPalette
        open={true}
        onClose={vi.fn()}
        agents={[]}
        onNavigate={onNavigate}
        onRunAgent={vi.fn()}
        onResetSandbox={onResetSandbox}
      />
    );
    const input = screen.getByPlaceholderText(/输入模块名/);
    fireEvent.change(input, { target: { value: '重置沙箱' } });
    fireEvent.click(screen.getByText(/一键重置沙箱演示数据/));
    expect(onResetSandbox).toHaveBeenCalledTimes(1);
  });

  it('renders v69 CoreProductivityView with 5 pillar tabs and Auto-Pilot trigger', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          estimated_man_days_saved: 5.5,
          efficiency_multiplier: '3.8x',
          reusable_assets_count: 4,
          manual_ledgers_built: 1,
          adopted_interview_mappings: 2,
          completed_steps: 3,
          total_steps: 5,
          readiness_pct: 60,
          items: [],
        }),
      })
    );
    render(<CoreProductivityView refreshKey={0} />);
    await waitFor(() => {
      expect(screen.getByText(/5.5 人天/)).toBeTruthy();
    });
    expect(screen.getByText(/AI 实施五大核心生产力中心/)).toBeTruthy();
    expect(screen.getByText(/一键自治跑通五大引擎/)).toBeTruthy();
    expect(screen.getByText(/访谈→IT-Mapping 抽取/)).toBeTruthy();
    expect(screen.getByText(/差异五维定性 & 补录台账/)).toBeTruthy();
    vi.unstubAllGlobals();
  });
});
