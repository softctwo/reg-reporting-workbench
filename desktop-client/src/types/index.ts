export type ModuleId =
  | 'core_productivity'
  | 'overview'
  | 'delivery_batch'
  | 'workflow_dag'
  | 'enterprise_mappings'
  | 'wbs_planner'
  | 'expert_toolkit'
  | 'reg_analytics_ops'
  | 'specialized_eng'
  | 'sql_console'
  | 'ticket_board'
  | 'packet_db'
  | 'policy'
  | 'metadata'
  | 'etl'
  | 'quality'
  | 'init_hist'
  | 'detail_diff'
  | 'attribution'
  | 'compliance'
  | 'cross_regime'
  | 'delivery_docs'
  | 'weekly_report'
  | 'deploy_ops';

export interface AgentSpec {
  id: string;
  name: string;
  group: string;
  phase_label: string;
  version: string;
  hitl_required: boolean;
  hitl_action_type: string | null;
  description: string;
  system_prompt: string;
  input_schema: Record<string, unknown>;
  output_schema: Record<string, unknown>;
  bound_tools: string[];
  raw_yaml: string;
}

export interface HitlRequest {
  id: string;
  agent_id: string;
  action_type: string;
  risk_level: string;
  title: string;
  preview_payload: Record<string, unknown>;
  impact_scope: string;
  status: 'PENDING' | 'APPROVED' | 'REJECTED' | 'EXECUTED';
  created_at: string;
  reviewer?: string | null;
  comment?: string | null;
  token?: string | null;
}

export interface CopilotEvent {
  id: string;
  type: 'thought' | 'tool_call' | 'observation' | 'hitl_required' | 'result' | 'user' | 'error';
  agent_id?: string;
  agent_name?: string;
  title?: string;
  content: string;
  timestamp: string;
}

export interface HealthStatus {
  status: string;
  sandbox_plane: string;
  agents_loaded: number;
  hosts_online: number;
  table_counts: Record<string, number>;
  llm: {
    mode: string;
    base_url: string;
    model: string;
    has_api_key: boolean;
  };
}
