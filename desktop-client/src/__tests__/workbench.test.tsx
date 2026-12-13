import { describe, expect, it, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { TopBar } from '../components/TopBar';
import { SidebarNav } from '../components/SidebarNav';
import { SpecBrowserModal } from '../components/SpecBrowserModal';
import { LineageSvgGraph } from '../components/LineageSvgGraph';

describe('RegPilot Desktop Workbench Components', () => {
  it('renders TopBar with sandbox health, SDD v9.0 badge and RBAC switcher', () => {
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
    expect(screen.getByText(/SDD v12.0/)).toBeTruthy();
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
});
