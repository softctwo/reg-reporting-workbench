import { useEffect, useState } from 'react';
import { TerminalSquare, Server, Rocket, RotateCcw, Sparkles, ShieldAlert } from 'lucide-react';
import { apiGet, streamSse } from '../api/client';
import type { HitlRequest } from '../types';

interface Props {
  refreshKey: number;
  hitlRequests: HitlRequest[];
  onRefreshAll: () => void;
  onRunAgent: (agentId: string, payload?: Record<string, unknown>) => Promise<void>;
}

export function DeployOpsView({ refreshKey, hitlRequests, onRefreshAll, onRunAgent }: Props) {
  const [hosts, setHosts] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [selectedHost, setSelectedHost] = useState('PROD-REG-APP-02');
  const [deployMode, setDeployMode] = useState<'ONECLICK' | 'SSH_REMOTE'>('SSH_REMOTE');
  const [packageVersion, setPackageVersion] = useState('reg-platform-v5.4.2-2026Q4');
  const [useRealSsh, setUseRealSsh] = useState(false);
  const [realHost, setRealHost] = useState('');
  const [realPort, setRealPort] = useState('22');
  const [realUser, setRealUser] = useState('root');
  const [realPassword, setRealPassword] = useState('');
  const [realCmd, setRealCmd] = useState("uname -a && uptime && df -h / | tail -n 1");
  const [faultInject, setFaultInject] = useState<'none' | 'port_conflict' | 'disk_full' | 'flyway_checksum'>('none');
  const [scriptsBundle, setScriptsBundle] = useState<{ deploy_sh: string; ansible_playbook: string } | null>(null);
  const [termLines, setTermLines] = useState<string[]>([
    '$ RegPilot SSH & One-Click Deployment Sandbox Ready.',
    '$ 安全规范：所有远程主机变更必须先发起 Agent 预检并在右侧桌面端 HITL 签批后方可执行。',
  ]);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    apiGet<{ hosts: any[]; history: any[] }>('/api/deploy/hosts').then((res) => {
      setHosts(res.hosts);
      setHistory(res.history);
    });
  }, [refreshKey]);

  const approvedDeployToken = hitlRequests.find(
    (r) =>
      r.status === 'APPROVED' &&
      r.action_type === 'deploy_execute' &&
      r.preview_payload?.host_id === selectedHost
  )?.token;

  const handleRequestApproval = async () => {
    const agentId = deployMode === 'ONECLICK' ? '12_oneclick_deployer' : '13_ssh_remote_deployer';
    await onRunAgent(agentId, { host_id: selectedHost, package_version: packageVersion });
  };

  const handleExecuteDeploy = async () => {
    if (running) return;
    setRunning(true);
    setTermLines((prev) => [
      ...prev,
      `\n>>> 启动 ${deployMode === 'ONECLICK' ? '智能一键部署' : 'AI SSH 远程部署'} -> ${useRealSsh ? realHost : selectedHost} (${packageVersion})`,
    ]);
    try {
      await streamSse(
        '/api/deploy/ssh/execute',
        {
          mode: deployMode,
          host_id: selectedHost,
          package_version: packageVersion,
          hitl_token: approvedDeployToken,
          fault_inject: faultInject,
          ssh_override: useRealSsh && realHost
            ? {
                host: realHost,
                port: Number(realPort) || 22,
                username: realUser,
                password: realPassword,
                command: realCmd,
              }
            : undefined,
        },
        (evt) => {
          if (evt.event === 'step') {
            setTermLines((prev) => [...prev, `\n== ${evt.step_title} ==`, ...(evt.lines || [])]);
          }
        }
      );
      onRefreshAll();
    } catch (e: any) {
      setTermLines((prev) => [...prev, `[GATE BLOCKED] ${e.message}`]);
    } finally {
      setRunning(false);
    }
  };

  const handleRollback = async () => {
    if (running) return;
    setRunning(true);
    setTermLines((prev) => [...prev, `\n>>> 触发安全回滚 -> ${selectedHost} (reg-platform-v5.4.1-2026Q3)`]);
    try {
      await streamSse(
        '/api/deploy/ssh/rollback',
        { host_id: selectedHost, target_version: 'reg-platform-v5.4.1-2026Q3' },
        (evt) => {
          if (evt.event === 'step') {
            setTermLines((prev) => [...prev, `\n== ${evt.step_title} ==`, ...(evt.lines || [])]);
          }
        }
      );
      onRefreshAll();
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="p-6 space-y-5 max-w-6xl">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-slate-900">12 智能一键应用部署 & 13 AI SSH 远程服务器部署</h2>
          <p className="text-xs text-slate-500 mt-0.5">支持金融内网虚拟主机沙箱流式部署与真实 Linux SSH 主机（Paramiko）双模式，强制 HITL 高危签批与一键回滚</p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <button
            onClick={handleRequestApproval}
            className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium flex items-center gap-1.5 cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5" />
            1. AI 预检并发起 HITL 签批
          </button>
          <button
            onClick={handleExecuteDeploy}
            disabled={running}
            className={`px-3.5 py-2 rounded-lg text-xs font-medium flex items-center gap-1.5 cursor-pointer ${
              approvedDeployToken
                ? 'bg-emerald-600 hover:bg-emerald-700 text-white'
                : 'bg-slate-200 text-slate-600 hover:bg-slate-300'
            }`}
          >
            <Rocket className="w-3.5 h-3.5" />
            {approvedDeployToken ? '2. 已获批：执行部署流' : '2. 执行部署 (需先签批)'}
          </button>
          <button
            onClick={handleRollback}
            disabled={running}
            className="px-3 py-2 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-medium flex items-center gap-1 cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            一键回滚
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {hosts.map((h) => (
          <button
            key={h.host_id}
            onClick={() => setSelectedHost(h.host_id)}
            className={`p-4 rounded-xl border text-left transition cursor-pointer ${
              selectedHost === h.host_id
                ? 'bg-indigo-50/70 border-indigo-400 shadow-xs'
                : 'bg-white border-slate-200 hover:border-slate-300'
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs font-bold text-slate-900 flex items-center gap-1.5">
                <Server className="w-3.5 h-3.5 text-indigo-600" />
                {h.host_id}
              </span>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-700 font-semibold">{h.env}</span>
            </div>
            <div className="text-[11px] text-slate-500 mt-1">{h.role}</div>
            <div className="text-[11px] font-mono text-slate-600 mt-2">
              {h.ip}:{h.port} · CPU {h.cpu_usage} · 磁盘 {h.disk_free_gb}GB
            </div>
            <div className="text-[11px] mt-1 text-indigo-700 font-mono">当前版本: {h.current_version}</div>
          </button>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-3 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <label className="font-semibold text-slate-700">部署模式：</label>
            <button
              onClick={() => setDeployMode('ONECLICK')}
              className={`px-3 py-1 rounded-md border cursor-pointer ${
                deployMode === 'ONECLICK' ? 'bg-slate-900 text-white border-slate-900' : 'bg-white text-slate-600 border-slate-200'
              }`}
            >
              12 智能一键应用部署
            </button>
            <button
              onClick={() => setDeployMode('SSH_REMOTE')}
              className={`px-3 py-1 rounded-md border cursor-pointer ${
                deployMode === 'SSH_REMOTE' ? 'bg-slate-900 text-white border-slate-900' : 'bg-white text-slate-600 border-slate-200'
              }`}
            >
              13 AI SSH 远程服务器部署
            </button>
          </div>

          <div className="flex items-center gap-3">
            <select
              value={faultInject}
              onChange={(e) => setFaultInject(e.target.value as any)}
              className="border border-slate-200 rounded-md px-2 py-1 text-xs bg-slate-50 text-slate-700"
              title="故障注入与AI自愈演练"
            >
              <option value="none">正常部署模式</option>
              <option value="port_conflict">故障演练：8080端口冲突</option>
              <option value="disk_full">故障演练：备份盘空间满</option>
              <option value="flyway_checksum">故障演练：Flyway校验冲突</option>
            </select>
            <button
              onClick={() =>
                apiGet<{ deploy_sh: string; ansible_playbook: string }>(
                  `/api/deploy/scripts/${selectedHost}?package_version=${encodeURIComponent(packageVersion)}`
                ).then(setScriptsBundle)
              }
              className="px-2.5 py-1 rounded-md border border-indigo-200 bg-indigo-50 text-indigo-700 hover:bg-indigo-100 cursor-pointer"
            >
              生成 deploy.sh / Ansible
            </button>
            <input
              value={packageVersion}
              onChange={(e) => setPackageVersion(e.target.value)}
              className="border border-slate-200 rounded-md px-2.5 py-1 font-mono text-xs w-52"
            />
            <label className="flex items-center gap-1.5 text-slate-600 cursor-pointer">
              <input type="checkbox" checked={useRealSsh} onChange={(e) => setUseRealSsh(e.target.checked)} />
              真实 SSH (Paramiko)
            </label>
          </div>
        </div>

        {useRealSsh && (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-2 pt-2 border-t border-slate-100">
            <input placeholder="主机 IP" value={realHost} onChange={(e) => setRealHost(e.target.value)} className="border border-slate-200 rounded px-2.5 py-1.5" />
            <input placeholder="端口(22)" value={realPort} onChange={(e) => setRealPort(e.target.value)} className="border border-slate-200 rounded px-2.5 py-1.5" />
            <input placeholder="用户名" value={realUser} onChange={(e) => setRealUser(e.target.value)} className="border border-slate-200 rounded px-2.5 py-1.5" />
            <input type="password" placeholder="SSH 密码" value={realPassword} onChange={(e) => setRealPassword(e.target.value)} className="border border-slate-200 rounded px-2.5 py-1.5" />
            <input placeholder="远程指令" value={realCmd} onChange={(e) => setRealCmd(e.target.value)} className="border border-slate-200 rounded px-2.5 py-1.5 font-mono" />
          </div>
        )}

        {!approvedDeployToken && (
          <div className="flex items-center gap-1.5 text-[11px] text-amber-700 bg-amber-50 border border-amber-200 px-3 py-1.5 rounded-lg">
            <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
            <span>当前主机 {selectedHost} 尚未持有有效 HITL 审批令牌，请先点击“1. AI 预检并发起 HITL 签批”并在右侧办公智能体面板批准。</span>
          </div>
        )}
      </div>

      <div className="bg-slate-950 rounded-xl border border-slate-800 overflow-hidden shadow-sm">
        <div className="px-4 py-2.5 bg-slate-900 border-b border-slate-800 flex items-center justify-between text-xs text-slate-300">
          <span className="flex items-center gap-2 font-mono">
            <TerminalSquare className="w-4 h-4 text-emerald-400" />
            regops@{useRealSsh && realHost ? realHost : selectedHost}:~ (SSH 实时流式终端)
          </span>
          <button
            onClick={() => setTermLines(['$ Terminal cleared.'])}
            className="text-[11px] text-slate-400 hover:text-slate-200 cursor-pointer"
          >
            清屏
          </button>
        </div>
        <pre className="p-4 text-xs font-mono leading-6 text-emerald-300 max-h-80 overflow-y-auto whitespace-pre-wrap">
          {termLines.join('\n')}
        </pre>
      </div>

      {scriptsBundle && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="bg-slate-950 rounded-xl border border-slate-800 p-4 text-slate-100">
            <div className="text-xs font-mono text-sky-400 mb-2">自动生成：deploy.sh ({selectedHost})</div>
            <pre className="text-[11px] font-mono text-emerald-300 overflow-x-auto max-h-60">{scriptsBundle.deploy_sh}</pre>
          </div>
          <div className="bg-slate-950 rounded-xl border border-slate-800 p-4 text-slate-100">
            <div className="text-xs font-mono text-amber-400 mb-2">自动生成：ansible-playbook.yml ({selectedHost})</div>
            <pre className="text-[11px] font-mono text-sky-200 overflow-x-auto max-h-60">{scriptsBundle.ansible_playbook}</pre>
          </div>
        </div>
      )}

      {history.length > 0 && (
        <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-2">
          <div className="text-xs font-semibold text-slate-700">本次会话部署与回滚历史</div>
          <div className="space-y-1.5">
            {history.map((h) => (
              <div key={h.deploy_id} className="text-xs flex items-center justify-between p-2 rounded bg-slate-50 border border-slate-100">
                <span className="font-mono font-semibold text-slate-800">{h.deploy_id} · {h.host_id}</span>
                <span className="font-mono text-indigo-700">{h.package_version}</span>
                <span className="px-2 py-0.5 rounded-full text-[11px] bg-emerald-100 text-emerald-700">{h.status}</span>
                <span className="text-slate-400">{h.timestamp}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
