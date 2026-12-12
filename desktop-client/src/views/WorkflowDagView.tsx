import { useEffect, useState } from 'react';
import { GitBranch, Play, PauseCircle, CheckCircle2, Loader2, ShieldAlert, FastForward } from 'lucide-react';
import { apiGet, streamSse } from '../api/client';

interface DagNode {
  step: number;
  stage: string;
  agent_id: string;
  label: string;
  hitl: boolean;
}

interface Props {
  onRefreshAll: () => void;
}

export function WorkflowDagView({ onRefreshAll }: Props) {
  const [nodes, setNodes] = useState<DagNode[]>([]);
  const [nodeStatus, setNodeStatus] = useState<Record<number, 'IDLE' | 'RUNNING' | 'DONE' | 'PAUSED'>>({});
  const [nodeSummary, setNodeSummary] = useState<Record<number, string>>({});
  const [pauseOnHitl, setPauseOnHitl] = useState(true);
  const [nextStep, setNextStep] = useState<number>(1);
  const [running, setRunning] = useState(false);
  const [banner, setBanner] = useState<string>('');

  useEffect(() => {
    apiGet<{ nodes: DagNode[] }>('/api/workflow/dag').then((res) => setNodes(res.nodes));
  }, []);

  const runPipeline = async (startStep: number) => {
    if (running) return;
    setRunning(true);
    setBanner('');
    if (startStep === 1) {
      setNodeStatus({});
      setNodeSummary({});
    }
    try {
      await streamSse(
        '/api/workflow/dag/run',
        { start_step: startStep, pause_on_hitl: pauseOnHitl },
        (evt) => {
          if (evt.event === 'dag_node_start') {
            setNodeStatus((s) => ({ ...s, [evt.step]: 'RUNNING' }));
          } else if (evt.event === 'dag_node_done') {
            setNodeStatus((s) => ({ ...s, [evt.step]: 'DONE' }));
            setNodeSummary((m) => ({ ...m, [evt.step]: evt.conclusion }));
          } else if (evt.event === 'dag_paused_hitl') {
            setNodeStatus((s) => ({ ...s, [evt.step]: 'PAUSED' }));
            setNodeSummary((m) => ({ ...m, [evt.step]: evt.conclusion }));
            setNextStep(evt.next_step);
            setBanner(`流水线已在第 ${evt.step} 步【${evt.label}】自动挂起等待 HITL 人工签批（${evt.hitl_request?.id}）。请在右侧办公智能体审批后点击“从第 ${evt.next_step} 步继续”。`);
            onRefreshAll();
          } else if (evt.event === 'dag_complete') {
            setNextStep(1);
            setBanner(evt.message);
            onRefreshAll();
          }
        }
      );
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <GitBranch className="w-5 h-5 text-indigo-600" />
            Policy-to-Deploy 多 Agent 端到端编排流水线 (DAG)
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            一键串联 12 个监管实施节点（发文解读 → 元数据 → ETL造数 → 质量测试 → 历史/明细比对 → 血缘归因 → 合规与跨制度 → 文档周报 → SSH部署），高危节点自动挂起 HITL 门禁
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <label className="text-xs text-slate-600 flex items-center gap-1.5 mr-2 cursor-pointer">
            <input type="checkbox" checked={pauseOnHitl} onChange={(e) => setPauseOnHitl(e.target.checked)} />
            高危节点自动挂起 HITL
          </label>
          <button
            onClick={() => runPipeline(1)}
            disabled={running}
            className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            {running ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            从头启动全链路编排
          </button>
          {nextStep > 1 && (
            <button
              onClick={() => runPipeline(nextStep)}
              disabled={running}
              className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
            >
              <FastForward className="w-3.5 h-3.5" />
              从第 {nextStep} 步继续
            </button>
          )}
        </div>
      </div>

      {banner && (
        <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-600 shrink-0" />
          <span>{banner}</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {nodes.map((n) => {
          const st = nodeStatus[n.step] || 'IDLE';
          return (
            <div
              key={n.step}
              className={`rounded-xl border p-4 bg-white space-y-2 transition ${
                st === 'RUNNING'
                  ? 'border-indigo-500 ring-2 ring-indigo-100'
                  : st === 'PAUSED'
                  ? 'border-amber-400 bg-amber-50/40'
                  : st === 'DONE'
                  ? 'border-emerald-300 bg-emerald-50/20'
                  : 'border-slate-200'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                  Step {n.step} · {n.stage}
                </span>
                {st === 'RUNNING' && <Loader2 className="w-4 h-4 text-indigo-600 animate-spin" />}
                {st === 'DONE' && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}
                {st === 'PAUSED' && <PauseCircle className="w-4 h-4 text-amber-600" />}
                {st === 'IDLE' && n.hitl && (
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 font-semibold">HITL 门禁</span>
                )}
              </div>
              <div className="font-semibold text-sm text-slate-900">{n.label}</div>
              <div className="text-[11px] font-mono text-slate-400">{n.agent_id}</div>
              {nodeSummary[n.step] && (
                <div className="text-[11px] text-slate-600 bg-slate-50 p-2 rounded border border-slate-100 leading-relaxed">
                  {nodeSummary[n.step]}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
