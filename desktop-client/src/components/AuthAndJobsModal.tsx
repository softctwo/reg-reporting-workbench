import { useEffect, useState } from 'react';
import { X, ShieldCheck, Activity, HardDriveDownload, FileDown, Play, LogOut } from 'lucide-react';
import { apiGet, apiPost } from '../api/client';

interface AuthAndJobsModalProps {
  open: boolean;
  onClose: () => void;
  authUser: { username: string; role: string; display_name: string } | null;
  onLoginSuccess: (token: string, user: { username: string; role: string; display_name: string }) => void;
  onLogout: () => void;
}

export function AuthAndJobsModal({
  open,
  onClose,
  authUser,
  onLoginSuccess,
  onLogout,
}: AuthAndJobsModalProps) {
  const [tab, setTab] = useState<'auth' | 'jobs'>('auth');
  const [username, setUsername] = useState('pmo');
  const [password, setPassword] = useState('RegPilot@2026');
  const [authMsg, setAuthMsg] = useState('');
  const [jobs, setJobs] = useState<any[]>([]);
  const [backups, setBackups] = useState<any[]>([]);
  const [opsMsg, setOpsMsg] = useState('');

  const loadJobsAndBackups = async () => {
    try {
      const [jRes, bRes] = await Promise.all([
        apiGet<{ jobs: any[] }>('/api/jobs'),
        apiGet<{ backups: any[] }>('/api/ops/backups'),
      ]);
      setJobs(jRes.jobs || []);
      setBackups(bRes.backups || []);
    } catch {
      // ignore in offline test environments
    }
  };

  useEffect(() => {
    if (open && tab === 'jobs') {
      loadJobsAndBackups();
    }
  }, [open, tab]);

  if (!open) return null;

  const handleLogin = async () => {
    try {
      const res = await apiPost<any>('/api/auth/login', { username, password });
      onLoginSuccess(res.access_token, res.user);
      setAuthMsg(`✓ 登录成功：${res.user.display_name}（已签发 HS256 JWT，强制绑定角色 ${res.user.role}）`);
    } catch (e) {
      setAuthMsg(`✗ 登录失败：${String(e)}`);
    }
  };

  const handleSubmitAsyncJob = async (jobType: string, title: string) => {
    const j = await apiPost<any>('/api/jobs/submit', { job_type: jobType, title });
    setOpsMsg(`✓ 已提交异步任务 ${j.job_id}（${title}）`);
    setTimeout(loadJobsAndBackups, 300);
  };

  const handleCreateBackup = async () => {
    const b = await apiPost<any>('/api/ops/backup', { label: '桌面端手动热备快照' });
    setOpsMsg(`✓ SQLite 状态库热备完成：${b.backup_id}（${(b.size_bytes / 1024).toFixed(1)} KB）`);
    await loadJobsAndBackups();
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="w-full max-w-2xl bg-white rounded-2xl border border-slate-200 shadow-2xl overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between bg-slate-50">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-blue-600" />
            <span className="font-bold text-sm text-slate-900">金融等保认证 & 异步运维中心（SDD v105.0）</span>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700 cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="px-5 pt-3 flex gap-2 border-b border-slate-100 text-xs">
          <button
            onClick={() => setTab('auth')}
            className={`px-3 py-2 font-semibold border-b-2 cursor-pointer ${
              tab === 'auth' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500'
            }`}
          >
            JWT 账号认证 (v101)
          </button>
          <button
            onClick={() => setTab('jobs')}
            className={`px-3 py-2 font-semibold border-b-2 cursor-pointer ${
              tab === 'jobs' ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500'
            }`}
          >
            异步任务队列 & 热备恢复 (v102-v104)
          </button>
        </div>

        <div className="p-5 text-xs space-y-4 max-h-[70vh] overflow-y-auto">
          {tab === 'auth' ? (
            <div className="space-y-4">
              {authUser && (
                <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-between">
                  <div>
                    <div className="font-semibold text-emerald-900">当前已认证：{authUser.display_name}</div>
                    <div className="text-[11px] text-emerald-700">JWT 绑定角色：{authUser.role}</div>
                  </div>
                  <button
                    onClick={onLogout}
                    className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white border border-emerald-300 text-emerald-800 hover:bg-emerald-100 cursor-pointer"
                  >
                    <LogOut className="w-3.5 h-3.5" />
                    <span>注销</span>
                  </button>
                </div>
              )}

              <div className="grid grid-cols-2 gap-3">
                <label className="space-y-1">
                  <span className="font-medium text-slate-700">登录账号</span>
                  <input
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 font-mono"
                  />
                </label>
                <label className="space-y-1">
                  <span className="font-medium text-slate-700">密码</span>
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 font-mono"
                  />
                </label>
              </div>

              <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                <span>快捷测试账号：</span>
                {[
                  ['pmo', 'RegPilot@2026', 'PMO'],
                  ['approver', 'Approve@2026', '风控审批'],
                  ['etldev', 'EtlDev@2026', 'ETL研发'],
                  ['qatester', 'QaTest@2026', '测试QA'],
                ].map(([u, p, lbl]) => (
                  <button
                    key={u}
                    onClick={() => {
                      setUsername(u);
                      setPassword(p);
                    }}
                    className="px-2 py-0.5 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 cursor-pointer"
                  >
                    {lbl} ({u})
                  </button>
                ))}
              </div>

              <button
                onClick={handleLogin}
                className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-semibold cursor-pointer"
              >
                签发 HS256 JWT 并登录
              </button>
              {authMsg && <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-slate-700">{authMsg}</div>}
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-2">
                <button
                  onClick={() => handleSubmitAsyncJob('policy_impact_scan', '后台六层血缘穿透影响评估')}
                  className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-medium cursor-pointer"
                >
                  <Play className="w-3.5 h-3.5" />
                  <span>异步提交血缘穿透扫描</span>
                </button>
                <button
                  onClick={handleCreateBackup}
                  className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-medium cursor-pointer"
                >
                  <HardDriveDownload className="w-3.5 h-3.5" />
                  <span>创建 SQLite 热备快照 (v103)</span>
                </button>
                <a
                  href="/api/ops/audit/export.csv"
                  className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 font-medium"
                >
                  <FileDown className="w-3.5 h-3.5" />
                  <span>导出 SHA-256 审计 CSV (v104)</span>
                </a>
              </div>

              {opsMsg && <div className="p-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800">{opsMsg}</div>}

              <div className="space-y-1.5">
                <div className="font-semibold text-slate-800 flex items-center gap-1.5">
                  <Activity className="w-3.5 h-3.5 text-blue-600" />
                  <span>后台异步任务列表（{jobs.length}）</span>
                </div>
                {jobs.length === 0 ? (
                  <div className="text-slate-400 py-2">暂无后台任务记录</div>
                ) : (
                  jobs.slice(0, 6).map((j: any) => (
                    <div key={j.job_id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between">
                      <div>
                        <span className="font-mono font-bold text-slate-800">{j.job_id}</span> · {j.title}
                        <div className="text-[11px] text-slate-500">{j.stage_message}</div>
                      </div>
                      <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-mono font-semibold">
                        {j.status} {j.progress_pct}%
                      </span>
                    </div>
                  ))
                )}
              </div>

              <div className="space-y-1.5">
                <div className="font-semibold text-slate-800">SQLite 灾备快照列表（{backups.length}）</div>
                {backups.slice(0, 5).map((b: any) => (
                  <div key={b.backup_id} className="p-2 rounded bg-slate-50 border border-slate-200 flex items-center justify-between text-[11px]">
                    <span className="font-mono font-semibold">{b.backup_id}</span>
                    <span className="text-slate-500">{(b.size_bytes / 1024).toFixed(1)} KB · {b.modified_at}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
