import { useEffect, useState } from 'react';
import { PackageCheck, Database, Download, CheckCircle2, XCircle, Play, Upload } from 'lucide-react';
import { apiGet, apiPost } from '../api/client';

interface Props {
  refreshKey: number;
}

export function PacketAndDbView({ refreshKey }: Props) {
  const [preflight, setPreflight] = useState<any>(null);
  const [orgCode, setOrgCode] = useState('C5007831000017');
  const [reportDate, setReportDate] = useState('20261231');
  const [dbType, setDbType] = useState<'sandbox_duckdb' | 'sqlite' | 'postgresql'>('sandbox_duckdb');
  const [dsn, setDsn] = useState('');
  const [verifyResult, setVerifyResult] = useState<any>(null);
  const [dbErr, setDbErr] = useState('');
  const [packetFile, setPacketFile] = useState<File | null>(null);
  const [inspectResult, setInspectResult] = useState<any>(null);
  const [inspectErr, setInspectErr] = useState('');

  const handleInspectPacket = async () => {
    if (!packetFile) {
      setInspectErr('请选择外部 EAST 5.0 (.txt) 或 1104 (.xml) 报文文件。');
      return;
    }
    setInspectErr('');
    const fd = new FormData();
    fd.append('file', packetFile);
    const res = await fetch('/api/packets/inspect-upload', { method: 'POST', body: fd });
    if (!res.ok) {
      setInspectErr(await res.text());
      return;
    }
    setInspectResult(await res.json());
  };

  useEffect(() => {
    apiGet('/api/packets/preflight').then(setPreflight).catch(console.error);
  }, [refreshKey]);

  const handleVerifyDb = async () => {
    setDbErr('');
    try {
      const res = await apiPost('/api/db/verify-mappings', { db_type: dbType, dsn });
      setVerifyResult(res);
    } catch (e: any) {
      setVerifyResult(null);
      setDbErr(e.message);
    }
  };

  return (
    <div className="p-6 space-y-6 max-w-6xl">
      <div>
        <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
          <PackageCheck className="w-5 h-5 text-indigo-600" />
          报送报文终极质检出包 & 目标库 Schema 探活校验
        </h2>
        <p className="text-xs text-slate-500 mt-0.5">
          打通监管实施“最后一公里”：一键生成 EAST 5.0 `|$|` TXT + 1104 XML + 人行金数标准报送包 (.zip)，并支持连接目标库校验 IT-Mapping 源表字段真实存在性
        </p>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="font-bold text-sm text-slate-900">一、标准监管报送报文质检与一键出包</div>
            <div className="text-xs text-slate-500 mt-0.5">
              自动封装 EAST 5.0 (`|$|` 分隔 + SHA256 manifest.xml)、1104 G01 XML、人行金数 DKMX CSV 及质检报告
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <input
              value={orgCode}
              onChange={(e) => setOrgCode(e.target.value)}
              placeholder="金融机构编码"
              className="border border-slate-200 rounded-lg px-2.5 py-1.5 font-mono w-40"
            />
            <input
              value={reportDate}
              onChange={(e) => setReportDate(e.target.value)}
              placeholder="报送日期"
              className="border border-slate-200 rounded-lg px-2.5 py-1.5 font-mono w-28"
            />
            <a
              href={`/api/packets/export.zip?org_code=${encodeURIComponent(orgCode)}&report_date=${encodeURIComponent(reportDate)}`}
              className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-medium flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" />
              导出标准报送包 (.zip)
            </a>
          </div>
        </div>

        {preflight && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            {preflight.checks.map((c: any) => (
              <div key={c.check_id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-start justify-between gap-2">
                <div>
                  <div className="font-semibold text-slate-800">{c.check_id} · {c.name}</div>
                  <div className="text-[11px] text-slate-500 mt-0.5">{c.detail}</div>
                </div>
                {c.status === 'PASS' ? (
                  <span className="inline-flex items-center gap-1 text-emerald-700 bg-emerald-100 px-2 py-0.5 rounded-full text-[11px] shrink-0">
                    <CheckCircle2 className="w-3 h-3" /> 通过
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-rose-700 bg-rose-100 px-2 py-0.5 rounded-full text-[11px] shrink-0">
                    <XCircle className="w-3 h-3" /> 拦截 ({c.count})
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 font-bold text-sm text-slate-900">
            <Database className="w-4 h-4 text-indigo-600" />
            <span>二、目标数据库 Schema 嗅探 & Mapping-to-DB 探活校验</span>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <select
              value={dbType}
              onChange={(e) => setDbType(e.target.value as any)}
              className="border border-slate-200 rounded-lg px-2.5 py-1.5 bg-slate-50"
            >
              <option value="sandbox_duckdb">内置 DuckDB 三层数仓沙箱</option>
              <option value="sqlite">外部 SQLite 文件 (sqlite:///...)</option>
              <option value="postgresql">外部 PostgreSQL / 达梦PG兼容</option>
            </select>
            {dbType !== 'sandbox_duckdb' && (
              <input
                value={dsn}
                onChange={(e) => setDsn(e.target.value)}
                placeholder={dbType === 'sqlite' ? 'sqlite:///path/to/uat.db' : 'postgresql://user:pwd@host:5432/db'}
                className="border border-slate-200 rounded-lg px-2.5 py-1.5 font-mono w-64"
              />
            )}
            <button
              onClick={handleVerifyDb}
              className="px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-medium flex items-center gap-1 cursor-pointer"
            >
              <Play className="w-3.5 h-3.5" />
              运行探活校验
            </button>
          </div>
        </div>

        {dbErr && <div className="text-xs text-rose-600 bg-rose-50 border border-rose-200 p-2.5 rounded-lg">{dbErr}</div>}

        {verifyResult && (
          <div className="space-y-3 text-xs">
            <div className="text-slate-700 font-medium">
              目标库：{verifyResult.target}（嗅探到 {verifyResult.db_table_count} 张物理表）｜ Mapping 探活通过率：
              <span className="font-bold text-emerald-600 ml-1">{verifyResult.pass_rate_pct}%</span>
            </div>
            <table className="w-full border border-slate-200 rounded-lg overflow-hidden">
              <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="text-left py-2 px-3">Mapping 编号</th>
                  <th className="text-left py-2 px-3">源表名</th>
                  <th className="text-left py-2 px-3">探活状态</th>
                  <th className="text-left py-2 px-3">详情</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {verifyResult.results.map((r: any) => (
                  <tr key={r.mapping_id}>
                    <td className="py-2 px-3 font-mono font-bold text-indigo-700">{r.mapping_id}</td>
                    <td className="py-2 px-3 font-mono text-slate-800">{r.source_table}</td>
                    <td className="py-2 px-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] font-medium ${
                          r.status === 'VERIFIED' ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'
                        }`}
                      >
                        {r.status}
                      </span>
                    </td>
                    <td className="py-2 px-3 text-slate-600">{r.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="font-bold text-sm text-slate-900 flex items-center gap-2">
              <Upload className="w-4 h-4 text-indigo-600" />
              三、外部监管报文逆向体检 & 新旧报文文件端到端对账
            </div>
            <div className="text-slate-500 mt-0.5">
              上传行方旧系统导出的 EAST 5.0 `|$|` TXT 或 1104 G01 XML，自动体检格式并与新集市 RPT 逐行验收比对
            </div>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="file"
              accept=".txt,.xml"
              onChange={(e) => setPacketFile(e.target.files?.[0] || null)}
              className="border border-slate-200 rounded-lg px-2.5 py-1 bg-slate-50"
            />
            <button
              onClick={handleInspectPacket}
              className="px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-medium cursor-pointer"
            >
              逆向解析与对账
            </button>
          </div>
        </div>
        {inspectErr && <div className="text-rose-600">{inspectErr}</div>}
        {inspectResult && (
          <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200 space-y-2">
            <div className="flex flex-wrap gap-4 font-semibold text-slate-800">
              <span>报文类型：{inspectResult.packet_type}</span>
              <span>格式体检：{inspectResult.format_valid ? '通过' : `异常 (${inspectResult.format_errors.length}处)`}</span>
              <span>上传记录：{inspectResult.uploaded_records}</span>
              <span>一致：{inspectResult.matched_count} ｜ 差异：{inspectResult.diff_count}（一致率 {inspectResult.match_rate_pct}%）</span>
            </div>
            {inspectResult.format_errors?.length > 0 && (
              <div className="text-rose-700 font-mono text-[11px]">{inspectResult.format_errors.join('；')}</div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
