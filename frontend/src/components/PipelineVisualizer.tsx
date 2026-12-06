import React from 'react';
import { ChevronRight } from 'lucide-react';
import type { PipelineResult } from '../types';

interface PipelineVisualizerProps {
  data: PipelineResult | null;
  activeStage: number;
  onSelectStage: (stage: number) => void;
}

export const PipelineVisualizer: React.FC<PipelineVisualizerProps> = ({
  data,
  activeStage,
  onSelectStage,
}) => {
  const stages = [
    {
      id: 1,
      step: '01',
      label: '거시 국면',
      meta: data ? data.macro_step.regime.split(' (')[0] : '국면 진단',
    },
    {
      id: 2,
      step: '02',
      label: 'CMA 기대수익',
      meta: data ? `${data.cma_step.asset_count}개 자산` : '18개 자산',
    },
    {
      id: 3,
      step: '03',
      label: 'OAS 공분산',
      meta: data ? `수축 ${Math.round(data.covariance_step.shrinkage_intensity * 100)}%` : '수축 추정',
    },
    {
      id: 4,
      step: '04',
      label: 'PC 최적화',
      meta: data ? `${data.pc_step.methods_count}개 모델 · Vol Scaling` : '모델 최적화',
    },
    {
      id: 5,
      step: '05',
      label: '동적 보르다 투표',
      meta: data ? `1위 ${data.review_step.top_5[0]?.name.split(' (')[0]}` : 'CRO + 심사역',
    },
    {
      id: 6,
      step: '06',
      label: 'CIO 최종 앙상블',
      meta: data ? `기대수익 ${data.ensemble_step.final_portfolio.expected_return_pct}%` : '역추적오차 결합',
    },
  ];

  return (
    <div className="bg-white border-b border-slate-200 no-print">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-2 overflow-x-auto">
        <div className="flex items-center gap-1 min-w-max">
          {stages.map((s, idx) => {
            const active = activeStage === s.id;
            return (
              <React.Fragment key={s.id}>
                <button
                  type="button"
                  onClick={() => onSelectStage(s.id)}
                  className={`flex items-center gap-2 px-2.5 py-1.5 rounded-md text-left transition ${
                    active
                      ? 'bg-blue-50 text-blue-900 ring-1 ring-blue-200'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  <span
                    className={`font-mono text-[10px] font-bold px-1.5 py-0.5 rounded ${
                      active ? 'bg-blue-700 text-white' : 'bg-slate-200/80 text-slate-600'
                    }`}
                  >
                    {s.step}
                  </span>
                  <div className="leading-tight">
                    <div className={`text-xs font-semibold ${active ? 'text-blue-950' : 'text-slate-800'}`}>
                      {s.label}
                    </div>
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
    </div>
  );
};
