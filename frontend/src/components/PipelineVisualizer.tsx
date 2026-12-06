import React, { useState } from 'react';
import { ChevronRight, ChevronDown, ChevronUp, CheckCircle2 } from 'lucide-react';
import type { PipelineResult } from '../types';

interface PipelineVisualizerProps {
  data: PipelineResult;
  activeStage: number;
  onSelectStage: (stage: number) => void;
}

export const PipelineVisualizer: React.FC<PipelineVisualizerProps> = ({
  data,
  activeStage,
  onSelectStage,
}) => {
  const [expanded, setExpanded] = useState(false);

  const stages = [
    { id: 1, step: '01', label: '거시 국면', meta: data.macro_step.regime.split(' (')[0] },
    { id: 2, step: '02', label: 'CMA 기대수익', meta: `${data.cma_step.asset_count}개 자산` },
    { id: 3, step: '03', label: 'OAS 공분산', meta: `수축 ${Math.round(data.covariance_step.shrinkage_intensity * 100)}%` },
    { id: 4, step: '04', label: 'PC 최적화', meta: `${data.pc_step.methods_count}개 모델 · Vol Scaling` },
    { id: 5, step: '05', label: '동적 보르다 투표', meta: `1위 ${data.review_step.top_5[0]?.name.split(' (')[0] ?? '-'}` },
    { id: 6, step: '06', label: 'CIO 앙상블', meta: `기대수익 ${data.ensemble_step.final_portfolio.expected_return_pct}%` },
  ];

  return (
    <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        className="w-full px-4 py-2.5 flex items-center justify-between gap-3 text-left hover:bg-slate-50 transition"
      >
        <div className="flex items-center gap-2 text-xs min-w-0">
          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 flex-shrink-0" />
          <span className="font-semibold text-slate-800 whitespace-nowrap">6단계 파이프라인 완료</span>
          <span className="hidden md:inline text-slate-400">·</span>
          <span className="hidden md:inline text-slate-500 truncate tabular-nums">
            {stages[0].meta} → {stages[1].meta} → {stages[3].meta} → {stages[4].meta} → {stages[5].meta}
          </span>
        </div>
        <span className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-700 whitespace-nowrap flex-shrink-0">
          <span>{expanded ? '접기' : '단계별 바로가기'}</span>
          {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </span>
      </button>

      {expanded && (
        <div className="px-4 py-3 border-t border-slate-200 bg-slate-50/70 overflow-x-auto">
          <div className="flex items-center gap-1.5 min-w-max">
            {stages.map((s, idx) => {
              const active = activeStage === s.id;
              return (
                <React.Fragment key={s.id}>
                  <button
                    type="button"
                    onClick={() => onSelectStage(s.id)}
                    className={`flex items-center gap-2 px-2.5 py-1.5 rounded-md text-left transition ${
                      active
                        ? 'bg-white text-blue-900 ring-1 ring-blue-300 shadow-sm'
                        : 'bg-white/70 text-slate-600 hover:bg-white border border-slate-200'
                    }`}
                  >
                    <span
                      className={`font-mono text-[10px] font-bold px-1.5 py-0.5 rounded ${
                        active ? 'bg-[#051C2C] text-white' : 'bg-slate-200 text-slate-700'
                      }`}
                    >
                      {s.step}
                    </span>
                    <div className="leading-tight">
                      <div className="text-xs font-semibold text-slate-900">{s.label}</div>
                      <div className="text-[10px] text-slate-500 tabular-nums">{s.meta}</div>
                    </div>
                  </button>
                  {idx < stages.length - 1 && (
                    <ChevronRight className="h-3.5 w-3.5 text-slate-300 flex-shrink-0" />
                  )}
                </React.Fragment>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
