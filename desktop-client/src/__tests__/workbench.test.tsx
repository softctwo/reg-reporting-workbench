import { describe, expect, it, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { TopBar } from '../components/TopBar';
import { SidebarNav } from '../components/SidebarNav';
import { SpecBrowserModal } from '../components/SpecBrowserModal';
import { LineageSvgGraph } from '../components/LineageSvgGraph';
import { CommandPalette } from '../components/CommandPalette';
import { CoreProductivityView } from '../views/CoreProductivityView';
import { AsrWorkbenchPanel } from '../views/core-prod/AsrWorkbenchPanel';
import { TopStatusBanners } from '../views/core-prod/TopStatusBanners';
import { ProductionSuiteDrawer } from '../views/core-prod/ProductionSuiteDrawer';
import { BranchPortalView } from '../views/BranchPortalView';
import { AuthAndJobsModal } from '../components/AuthAndJobsModal';
import { V3WorkbenchPanels } from '../views/core-prod/V3WorkbenchPanels';

describe('RegPilot Desktop Workbench Components', () => {
  it('renders TopBar with sandbox health, SDD v150.0 LTS badge, project isolation & RBAC switcher', () => {
    const onOpenSpecs = vi.fn();
    const onChangeRole = vi.fn();
    const onChangeProject = vi.fn();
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
        activeProjectId="default"
        onChangeProject={onChangeProject}
        copilotOpen={true}
        onToggleCopilot={vi.fn()}
        onOpenSpecs={onOpenSpecs}
        onOpenLlmSettings={vi.fn()}
      />
    );
    expect(screen.getByText(/SDD v150.0 LTS/)).toBeTruthy();
    expect(screen.getByText(/13 Agents/)).toBeTruthy();
    fireEvent.click(screen.getByText('SDD 规范契约'));
    expect(onOpenSpecs).toHaveBeenCalledTimes(1);
    fireEvent.change(screen.getByLabelText('RBAC角色切换'), { target: { value: 'BANK_APPROVER' } });
    expect(onChangeRole).toHaveBeenCalledWith('BANK_APPROVER');
    fireEvent.change(screen.getByLabelText('项目隔离空间切换'), { target: { value: 'jiangnan_rcb' } });
    expect(onChangeProject).toHaveBeenCalledWith('jiangnan_rcb');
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

  it('renders AsrWorkbenchPanel corrections diff and triggers custom phonetic rule save (v86)', () => {
    const onAdd = vi.fn();
    render(
      <AsrWorkbenchPanel
        asrCorrectRes={{
          correction_count: 2,
          corpus_total_samples: 5,
          corrections: [
            { wrong: '欧迪斯考龙', corrected: 'ods_core_loan', reason: '数仓表名音译纠偏' },
            { wrong: '意思特5.0', corrected: 'EAST 5.0', reason: '监管制度名音译纠偏' },
          ],
        }}
        onCloseCorrect={vi.fn()}
        customWrong="西比爱斯"
        onChangeCustomWrong={vi.fn()}
        customRight="CBS核心"
        onChangeCustomRight={vi.fn()}
        onAddCustomRule={onAdd}
        customRuleMsg=""
        asrKit={null}
        onCloseKit={vi.fn()}
      />
    );
    expect(screen.getByText(/修正 2 处音近错听/)).toBeTruthy();
    expect(screen.getByText('ods_core_loan')).toBeTruthy();
    fireEvent.click(screen.getByText('沉淀词条'));
    expect(onAdd).toHaveBeenCalledTimes(1);
  });

  it('renders AsrWorkbenchPanel LoRA kit download links and prompt preview (v86)', () => {
    render(
      <AsrWorkbenchPanel
        asrCorrectRes={null}
        onCloseCorrect={vi.fn()}
        customWrong=""
        onChangeCustomWrong={vi.fn()}
        customRight=""
        onChangeCustomRight={vi.fn()}
        onAddCustomRule={vi.fn()}
        customRuleMsg=""
        asrKit={{
          hotwords: {
            total_hotwords: 48,
            whisper_initial_prompt: '商业银行监管报送',
            funasr_hotwords_txt: 'ods_core_loan 35',
          },
          loraKit: {
            base_model: 'openai/whisper-large-v3-turbo',
            sample_count: 6,
            recommended_hardware: '单张 RTX 4090 (24GB)',
            finetune_script_py: 'LoraConfig(r=16)',
          },
        }}
        onCloseKit={vi.fn()}
      />
    );
    expect(screen.getByText(/热词 48 个/)).toBeTruthy();
    expect(screen.getByText(/下载离线 LoRA 微调包/)).toBeTruthy();
    expect(screen.getByText(/导出纠偏词典 JSON/)).toBeTruthy();
  });

  it('renders TopStatusBanners standup, autopilot and readiness progress (v86)', () => {
    render(
      <TopStatusBanners
        standup={{
          date: '2026-12-13',
          unresolved_diffs: 3,
          actions: [{ priority: 'P0', dept: '科技部', task: '修复表外欠息ETL' }],
        }}
        onCloseStandup={vi.fn()}
        autopilotRes={{
          completed_at: '2026-12-13 12:00',
          steps: [{ step: 1, name: '访谈抽Mapping', summary: '抽取4字段' }],
        }}
        onCloseAutopilot={vi.fn()}
        readiness={{
          completed_steps: 4,
          total_steps: 5,
          readiness_pct: 80,
          items: [{ id: '1', label: 'IT-Mapping就绪', done: true }],
        }}
      />
    );
    expect(screen.getByText(/驻场早会行动清单/)).toBeTruthy();
    expect(screen.getByText(/Auto-Pilot 五大核心引擎/)).toBeTruthy();
    expect(screen.getByText(/4\/5 \(80%\)/)).toBeTruthy();
  });

  it('renders Phase 2 & 3 ProductionSuiteDrawer with audio upload, RAG & policy impact (v100)', () => {
    render(<ProductionSuiteDrawer />);
    expect(screen.getByText(/Phase 2 & 3 深度 AI 与生产实战直通车/)).toBeTruthy();
    expect(screen.getByText(/上传会议录音/)).toBeTruthy();
    expect(screen.getByText(/本地 RAG 跨库判例/)).toBeTruthy();
    expect(screen.getByText(/监管修订发文六层血缘穿透/)).toBeTruthy();
  });

  it('renders independent BranchPortalView for token-authenticated branch submission (v93)', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          ledger_id: 'LDG-001',
          table_name: 'manual_supp_green_lgfv',
          display_name: '绿色金融专项补录台账',
          branch_task: { branch: '苏州分行', status: 'PENDING', deadline: '2026-12-31 18:00' },
        }),
      })
    );
    render(<BranchPortalView ledgerId="LDG-001" token="BR-TEST-01" />);
    await waitFor(() => {
      expect(screen.getByText('苏州分行')).toBeTruthy();
    });
    expect(screen.getByText(/RegPilot 分行独立补录门户/)).toBeTruthy();
    expect(screen.getByText(/确认提交补录明细至总行台账/)).toBeTruthy();
    vi.unstubAllGlobals();
  });

  it('renders AuthAndJobsModal for JWT login and async jobs/backup center (v105)', () => {
    render(
      <AuthAndJobsModal
        open={true}
        onClose={vi.fn()}
        authUser={null}
        onLoginSuccess={vi.fn()}
        onLogout={vi.fn()}
      />
    );
    expect(screen.getByText(/金融等保认证 & 异步运维中心/)).toBeTruthy();
    expect(screen.getByText(/签发 HS256 JWT 并登录/)).toBeTruthy();
    fireEvent.click(screen.getByText(/异步任务队列 & 热备恢复/));
    expect(screen.getByText(/创建 SQLite 热备快照/)).toBeTruthy();
    expect(screen.getByText(/导出 SHA-256 审计 CSV/)).toBeTruthy();
  });

  it('renders RegPilot 3.0 V3WorkbenchPanels with dual CSV reconcile, corpus studio & precheck gate (v140)', () => {
    render(<V3WorkbenchPanels />);
    expect(screen.getByText(/RegPilot 3.0 实战指挥台/)).toBeTruthy();
    expect(screen.getByText(/一键跑报送前五维预检绿码/)).toBeTruthy();
    expect(screen.getByText(/双 CSV 真实大表主键对齐对账台/)).toBeTruthy();
    expect(screen.getByText(/打开 ASR 语料并排校对台/)).toBeTruthy();
  });
});
