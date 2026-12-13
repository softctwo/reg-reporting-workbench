import { useEffect, useState } from 'react';
import { CheckCircle2, Send, ShieldCheck, ArrowLeft } from 'lucide-react';
import { apiGet, apiPost } from '../api/client';

interface BranchPortalViewProps {
  ledgerId: string;
  token: string;
  onExit?: () => void;
}

export function BranchPortalView({ ledgerId, token, onExit }: BranchPortalViewProps) {
  const [session, setSession] = useState<any>(null);
  const [error, setError] = useState('');
  const [submitter, setSubmitter] = useState('分行经办人');
  const [loanId, setLoanId] = useState('LN20269001');
  const [amt, setAmt] = useState('1250000');
  const [cat, setCat] = useState('G44-0102 清洁能源项目');
  const [result, setResult] = useState<any>(null);

  useEffect(() => {
    apiGet<any>(`/api/branch-portal/${encodeURIComponent(ledgerId)}?token=${encodeURIComponent(token)}`)
      .then((res) => {
        setSession(res);
        setError('');
      })
      .catch((e) => setError(String(e)));
  }, [ledgerId, token]);

  const handleSubmit = async () => {
    try {
      const res = await apiPost<any>(`/api/branch-portal/${encodeURIComponent(ledgerId)}/submit`, {
        token,
        submitter,
        rows: [
          {
            loan_id: loanId,
            supplement_amt: Number(amt) || 0,
            green_sub_cat: cat,
          },
        ],
      });
      setResult(res);
      setError('');
    } catch (e) {
      setError(String(e));
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 p-6 flex items-start justify-center">
      <div className="w-full max-w-2xl bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-5">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-blue-600 text-white flex items-center justify-center">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <div>
              <h1 className="text-base font-bold text-slate-900">RegPilot 分行独立补录门户（免登录 Token 鉴权）</h1>
              <p className="text-xs text-slate-500">SDD v93.0 · 填报数据实时回写总行监管补录台账与消差进度</p>
            </div>
          </div>
          {onExit && (
            <button
              onClick={onExit}
              className="flex items-center gap-1 text-xs text-slate-600 hover:text-slate-900 px-2.5 py-1.5 rounded-lg border border-slate-200 cursor-pointer"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>返回主工作台</span>
            </button>
          )}
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">
            鉴权或提交失败：{error}
          </div>
        )}

        {session && (
          <div className="space-y-4 text-xs">
            <div className="grid grid-cols-2 gap-3 bg-slate-50 p-3.5 rounded-xl border border-slate-200">
              <div>
                <div className="text-slate-400">所属机构</div>
                <div className="font-bold text-slate-900 mt-0.5">{session.branch_task.branch}</div>
              </div>
              <div>
                <div className="text-slate-400">补录台账 / 物理表</div>
                <div className="font-mono font-semibold text-blue-700 mt-0.5">
                  {session.ledger_id} ({session.table_name})
                </div>
              </div>
              <div>
                <div className="text-slate-400">当前状态</div>
                <div className="font-semibold text-emerald-700 mt-0.5">{session.branch_task.status}</div>
              </div>
              <div>
                <div className="text-slate-400">截止时间</div>
                <div className="font-medium text-slate-700 mt-0.5">{session.branch_task.deadline}</div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <label className="space-y-1">
                <span className="text-slate-600 font-medium">经办人姓名</span>
                <input
                  value={submitter}
                  onChange={(e) => setSubmitter(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-200"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-600 font-medium">借据编号 (loan_id)</span>
                <input
                  value={loanId}
                  onChange={(e) => setLoanId(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-200 font-mono"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-600 font-medium">补录金额 (元)</span>
                <input
                  value={amt}
                  onChange={(e) => setAmt(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-200 font-mono"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-600 font-medium">绿色/专项分类标识</span>
                <input
                  value={cat}
                  onChange={(e) => setCat(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-200"
                />
              </label>
            </div>

            <button
              onClick={handleSubmit}
              className="w-full flex items-center justify-center gap-2 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-semibold cursor-pointer"
            >
              <Send className="w-4 h-4" />
              <span>确认提交补录明细至总行台账</span>
            </button>

            {result && (
              <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-900 flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 mt-0.5 shrink-0" />
                <div>
                  <div className="font-semibold">
                    ✓ {result.branch} 提交成功！已入库 {result.accepted_rows} 笔，合计 ¥{Number(result.accepted_amt).toLocaleString()}
                  </div>
                  <div className="text-[11px] text-emerald-700 mt-0.5">
                    总行最新汇总完成率：{result.branch_summary?.completion_pct}%（{result.branch_summary?.submitted_branches}/{result.branch_summary?.total_branches} 家机构已完成）
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
