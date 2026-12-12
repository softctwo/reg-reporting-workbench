import type { ModuleId } from '../types';

interface Props {
  tableCounts: Record<string, number>;
  onNavigate: (m: ModuleId) => void;
}

export function LineageSvgGraph({ tableCounts, onNavigate }: Props) {
  const nodes = [
    // ODS Layer (x=24)
    { id: 'ods_core_loan_acct', layer: 'ODS', label: 'ods_core_loan_acct', cn: '核心贷款账务', x: 24, y: 24, target: 'sql_console' as ModuleId, alert: false },
    { id: 'ods_cms_contract', layer: 'ODS', label: 'ods_cms_contract', cn: '信贷合同与投向', x: 24, y: 112, target: 'sql_console' as ModuleId, alert: false },
    { id: 'ods_gl_balance', layer: 'ODS', label: 'ods_gl_balance', cn: '财务总账科目', x: 24, y: 200, target: 'sql_console' as ModuleId, alert: false },
    // RDM Layer (x=310)
    { id: 'rdm_loan_detail', layer: 'RDM', label: 'rdm_loan_detail', cn: '统一监管集市贷款宽表', x: 310, y: 92, target: 'etl' as ModuleId, alert: true },
    // RPT Layer (x=600)
    { id: 'rpt_1104_g01', layer: 'RPT', label: 'rpt_1104_g01', cn: '1104 G01 资产负债表', x: 600, y: 24, target: 'init_hist' as ModuleId, alert: true },
    { id: 'rpt_east5_xdjj', layer: 'RPT', label: 'rpt_east5_xdjj', cn: 'EAST 5.0 贷款借据表', x: 600, y: 112, target: 'quality' as ModuleId, alert: true },
    { id: 'rpt_pboc_dkmx', layer: 'RPT', label: 'rpt_pboc_dkmx', cn: '人行金数贷款明细表', x: 600, y: 200, target: 'cross_regime' as ModuleId, alert: false },
  ];

  const edges = [
    { x1: 214, y1: 54, x2: 310, y2: 118, label: 'IT-MAP-001' },
    { x1: 214, y1: 142, x2: 310, y2: 128, label: 'IT-MAP-002' },
    { x1: 214, y1: 230, x2: 600, y2: 62, label: '总分核对' },
    { x1: 510, y1: 114, x2: 600, y2: 54, label: 'IT-MAP-003' },
    { x1: 510, y1: 124, x2: 600, y2: 142, label: 'IT-MAP-004' },
    { x1: 510, y1: 134, x2: 600, y2: 230, label: 'IT-MAP-005' },
  ];

  const layerColor = (layer: string) =>
    layer === 'ODS'
      ? { bg: '#f8fafc', border: '#94a3b8', badge: '#334155' }
      : layer === 'RDM'
      ? { bg: '#eef2ff', border: '#6366f1', badge: '#4338ca' }
      : { bg: '#ecfdf5', border: '#10b981', badge: '#047857' };

  return (
    <div className="w-full overflow-x-auto">
      <svg viewBox="0 0 820 278" className="w-full min-w-[720px] h-auto select-none">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#6366f1" />
          </marker>
        </defs>

        {/* Layer column headers */}
        <text x="24" y="14" fontSize="10" fontWeight="700" fill="#64748b">ODS 源系统贴源层</text>
        <text x="310" y="14" fontSize="10" fontWeight="700" fill="#4f46e5">RDM 统一监管集市层</text>
        <text x="600" y="14" fontSize="10" fontWeight="700" fill="#059669">RPT 监管报送与检核层</text>

        {/* Edges */}
        {edges.map((e, i) => {
          const midX = (e.x1 + e.x2) / 2;
          const d = `M ${e.x1} ${e.y1} C ${midX} ${e.y1}, ${midX} ${e.y2}, ${e.x2} ${e.y2}`;
          return (
            <g key={i}>
              <path d={d} fill="none" stroke="#818cf8" strokeWidth="1.8" strokeDasharray={e.label === '总分核对' ? '4 3' : undefined} markerEnd="url(#arrow)" />
              <text x={midX} y={(e.y1 + e.y2) / 2 - 4} fontSize="9" fill="#64748b" textAnchor="middle">
                {e.label}
              </text>
            </g>
          );
        })}

        {/* Nodes */}
        {nodes.map((n) => {
          const c = layerColor(n.layer);
          const w = n.layer === 'RDM' ? 200 : 190;
          const rows = tableCounts[n.id] ?? 0;
          return (
            <g
              key={n.id}
              transform={`translate(${n.x}, ${n.y})`}
              onClick={() => onNavigate(n.target)}
              className="cursor-pointer group"
            >
              <rect
                width={w}
                height="62"
                rx="10"
                fill={c.bg}
                stroke={n.alert ? '#f43f5e' : c.border}
                strokeWidth={n.alert ? '1.8' : '1.3'}
              />
              <rect x="8" y="8" width="32" height="15" rx="4" fill={c.badge} />
              <text x="24" y="18.5" fontSize="8.5" fontWeight="700" fill="#ffffff" textAnchor="middle">
                {n.layer}
              </text>
              <text x={w - 10} y="18.5" fontSize="9.5" fontWeight="700" fill="#475569" textAnchor="end">
                {rows} 行
              </text>
              <text x="10" y="38" fontSize="11" fontWeight="700" fill="#0f172a" fontFamily="monospace">
                {n.label}
              </text>
              <text x="10" y="53" fontSize="9.5" fill="#64748b">
                {n.cn}
              </text>
              {n.alert && (
                <circle cx={w - 6} cy="6" r="5" fill="#f43f5e" />
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
