import { FileDown } from 'lucide-react';

interface AsrWorkbenchPanelProps {
  asrCorrectRes: any;
  onCloseCorrect: () => void;
  customWrong: string;
  onChangeCustomWrong: (v: string) => void;
  customRight: string;
  onChangeCustomRight: (v: string) => void;
  onAddCustomRule: () => void;
  customRuleMsg: string;
  asrKit: any;
  onCloseKit: () => void;
}

export function AsrWorkbenchPanel({
  asrCorrectRes,
  onCloseCorrect,
  customWrong,
  onChangeCustomWrong,
  customRight,
  onChangeCustomRight,
  onAddCustomRule,
  customRuleMsg,
  asrKit,
  onCloseKit,
}: AsrWorkbenchPanelProps) {
  return (
    <>
      {asrCorrectRes && (
        <div className="p-3 rounded-lg bg-amber-50/70 border border-amber-200 text-xs space-y-1.5">
          <div className="flex items-center justify-between font-semibold text-amber-900">
            <span>
              ✓ 金融元数据 ASR 后纠偏完成：修正 {asrCorrectRes.correction_count} 处音近错听（已自动回填至上方文本框，累计沉淀金标准微调语料 {asrCorrectRes.corpus_total_samples} 条）
            </span>
            <button onClick={onCloseCorrect} className="text-amber-700 hover:text-amber-900 cursor-pointer">
              收起
            </button>
          </div>
          {asrCorrectRes.corrections?.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {asrCorrectRes.corrections.map((c: any, idx: number) => (
                <span key={idx} className="px-2 py-0.5 rounded bg-white border border-amber-200 text-[11px] text-slate-700">
                  <span className="line-through text-rose-500">{c.wrong}</span> →{' '}
                  <span className="font-mono font-semibold text-emerald-700">{c.corrected}</span>{' '}
                  <span className="text-slate-400">({c.reason})</span>
                </span>
              ))}
            </div>
          ) : (
            <div className="text-[11px] text-amber-800">
              当前文本未命中音近错字（可尝试输入“意思特5.0的贷款余额从欧迪斯考龙的普林西波保映射，按基比四七五四清洗”体验纠偏效果）。
            </div>
          )}
          <div className="pt-2 border-t border-amber-200/70 flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-medium text-amber-900">扩充本行专属纠偏词条 (v83)：</span>
            <input
              value={customWrong}
              onChange={(e) => onChangeCustomWrong(e.target.value)}
              placeholder="ASR错听词（如 西比爱斯）"
              className="text-[11px] px-2 py-1 rounded border border-amber-200 bg-white w-40"
            />
            <span className="text-amber-600">→</span>
            <input
              value={customRight}
              onChange={(e) => onChangeCustomRight(e.target.value)}
              placeholder="标准表/字段/术语（如 CBS核心）"
              className="text-[11px] px-2 py-1 rounded border border-amber-200 bg-white w-44"
            />
            <button
              onClick={onAddCustomRule}
              className="px-2.5 py-1 rounded bg-amber-600 hover:bg-amber-700 text-white text-[11px] font-medium cursor-pointer"
            >
              沉淀词条
            </button>
            {customRuleMsg && <span className="text-[11px] text-emerald-700 font-medium">{customRuleMsg}</span>}
          </div>
        </div>
      )}
      {asrKit && (
        <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2 font-semibold text-slate-800">
            <span>🎙️ 银行监管领域 ASR 三层优化套件（热词 {asrKit.hotwords.total_hotwords} 个 · 金标准样本 {asrKit.loraKit.sample_count} 条）</span>
            <div className="flex items-center gap-2">
              <a
                href="/api/core-prod/asr/rules/export.json"
                target="_blank"
                rel="noreferrer"
                className="px-2.5 py-1 rounded bg-white hover:bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-medium"
              >
                导出纠偏词典 JSON
              </a>
              <a
                href="/api/core-prod/asr/lora-kit.zip"
                className="flex items-center gap-1 px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white text-[11px] font-medium"
              >
                <FileDown className="w-3.5 h-3.5" />
                <span>下载离线 LoRA 微调包 (.zip)</span>
              </a>
              <button onClick={onCloseKit} className="text-slate-500 hover:text-slate-800 cursor-pointer">
                收起
              </button>
            </div>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            <div>
              <div className="text-[11px] font-semibold text-slate-700 mb-1">
                Layer 1 · Whisper initial_prompt & FunASR hotwords.txt（零GPU即时提准）
              </div>
              <pre className="text-[10px] font-mono bg-white border border-slate-200 p-2 rounded max-h-36 overflow-auto whitespace-pre-wrap">
                {asrKit.hotwords.whisper_initial_prompt + '\n\n--- FunASR hotwords.txt ---\n' + asrKit.hotwords.funasr_hotwords_txt}
              </pre>
            </div>
            <div>
              <div className="text-[11px] font-semibold text-slate-700 mb-1">
                Layer 3 · {asrKit.loraKit.base_model} LoRA 微调脚本（{asrKit.loraKit.recommended_hardware}）
              </div>
              <pre className="text-[10px] font-mono bg-slate-900 text-emerald-300 p-2 rounded max-h-36 overflow-auto">
                {asrKit.loraKit.finetune_script_py}
              </pre>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
