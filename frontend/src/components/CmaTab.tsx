import React from 'react';
import { Scale, Database, RefreshCw } from 'lucide-react';
import type { PipelineResult } from '../types';

interface CmaTabProps {
  data: PipelineResult;
  isRunning?: boolean;
  onSelectScenario?: (macroPayload?: Record<string, unknown>) => void;
}

const MACRO_SCENARIOS: Array<{
  id: string;
  label: string;
  desc: string;
  payload?: Record<string, unknown>;
}> = [
  { id: 'fred_live', label: 'FRED 실데이터 기준', desc: '미국 연준 최신 공식 지표', payload: undefined },
  {
    id: 'stagflation',
    label: '스태그플레이션 충격',
    desc: '성장 둔화 + 고물가',
    payload: {
      scenario_id: 'stagflation',
      gdp_growth_revision: -0.35,
      payroll_trend: -0.40,
      cpi_inflation: 0.55,
      monetary_policy_stance: 0.30,
      financial_conditions: -0.25,
    },
  },
  {
    id: 'recession',
    label: '경기 침체 충격',
    desc: '성장 급락 + 물가 하락',
    payload: {
      scenario_id: 'recession',
      gdp_growth_revision: -0.65,
      payroll_trend: -0.55,
      cpi_inflation: -0.20,
      monetary_policy_stance: -0.40,
      financial_conditions: -0.60,
    },
  },
  {
    id: 'expansion',
    label: '연착륙 · 골디락스',
    desc: '견조한 성장 + 물가 안정',
    payload: {
      scenario_id: 'expansion',
      gdp_growth_revision: 0.45,
      payroll_trend: 0.35,
      cpi_inflation: 0.10,
      monetary_policy_stance: 0.0,
      financial_conditions: 0.35,
    },
  },
];

export const CmaTab: React.FC<CmaTabProps> = ({ data, isRunning, onSelectScenario }) => {
  const cmas = data.cma_step.cmas;
  const macro = data.macro_step;
  const allAssets = Object.values(cmas);
  const equityAssets = allAssets.filter((a) => a.category === '주식' || a.asset_id === 'reits');
  const activeScenario = macro.scenario_id || 'fred_live';
  const fredList = macro.fred_indicators ? Object.values(macro.fred_indicators) : [];

  const dims = [
    { label: '성장 모멘텀 (GDP · 고용)', val: macro.dimension_scores.growth },
    { label: '물가 압력 (CPI 인플레)', val: macro.dimension_scores.inflation },
    { label: '통화정책 (금리 기조)', val: macro.dimension_scores.monetary_policy },
    { label: '금융시장 여건 (신용)', val: macro.dimension_scores.financial_conditions },
  ];

  return (
    <div className="space-y-6">
      {/* 거시 시나리오 시뮬레이터 & FRED 원시 지표 바 */}
      <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs">
            <Database className="h-4 w-4 text-emerald-600 flex-shrink-0" />
            <span className="font-bold text-slate-900">거시 시나리오 시뮬레이터 (FRED 실데이터 + 스트레스 테스트)</span>
            {macro.fred_fetched_at && (
              <span className="text-[11px] text-slate-400 font-mono">FRED 기준일 {macro.fred_fetched_at}</span>
            )}
          </div>
          {isRunning && (
            <span className="inline-flex items-center gap-1 text-xs text-blue-700 font-medium">
              <RefreshCw className="h-3.5 w-3.5 animate-spin" />
              국면 재계산 중...
            </span>
          )}
        </div>

        {onSelectScenario && (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-2">
            {MACRO_SCENARIOS.map((sc) => {
              const active = activeScenario === sc.id;
              return (
                <button
                  key={sc.id}
                  type="button"
                  disabled={isRunning}
                  onClick={() => onSelectScenario(sc.payload)}
                  className={`text-left px-3 py-2 rounded-md border text-xs transition ${
                    active
                      ? 'bg-[#051C2C] text-white border-[#051C2C]'
                      : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                  }`}
                >
                  <div className="font-semibold">{sc.label}</div>
                  <div className={`text-[10px] mt-0.5 ${active ? 'text-slate-300' : 'text-slate-500'}`}>{sc.desc}</div>
                </button>
              );
            })}
          </div>
        )}

        {fredList.length > 0 && (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2 pt-2 border-t border-slate-100">
            {fredList.map((ind) => (
              <div key={ind.series_id} className="px-2.5 py-2 rounded bg-slate-50 border border-slate-200/80 text-[11px]">
                <div className="text-slate-500 truncate" title={ind.label}>{ind.label}</div>
                <div className="flex items-baseline justify-between mt-0.5 tabular-nums">
                  <span className="font-mono font-bold text-slate-900 text-xs">
                    {ind.value}{ind.unit}
                  </span>
                  <span className="font-mono text-[10px] text-slate-400">{ind.as_of.slice(0, 7)}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 거시 국면 진단 카드 */}
      <div className="bg-white border border-slate-200 rounded-lg p-5">
        <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-6">
          <div className="flex-1">
            <div className="flex items-center gap-1.5 text-[11px] font-bold text-blue-700 uppercase tracking-wider mb-1">
              <Scale className="h-3.5 w-3.5" />
              <span>Stage 1 · Macro Regime Conditioning</span>
            </div>
            <h3 className="text-lg font-bold text-slate-900">{macro.regime}</h3>
            <p className="text-xs text-slate-600 mt-1.5 leading-relaxed max-w-3xl">{macro.narrative}</p>
            <div className="mt-3 p-2.5 rounded-md bg-slate-50 border border-slate-200 text-xs text-slate-700">
              <strong className="text-slate-900">거시 운용 권고:</strong> {macro.recommendation}
            </div>
          </div>

          <div className="lg:w-80 flex-shrink-0 space-y-3 border-t lg:border-t-0 lg:border-l border-slate-200 pt-4 lg:pt-0 lg:pl-5">
            <div className="grid grid-cols-2 gap-3">
              <div className="p-3 rounded-md bg-slate-50 border border-slate-200">
                <div className="text-[11px] text-slate-500">판정 신뢰도</div>
                <div className="text-xl font-bold text-emerald-700 tabular-nums">
                  {Math.round(macro.confidence * 100)}%
                </div>
              </div>
              <div className="p-3 rounded-md bg-slate-50 border border-slate-200">
                <div className="text-[11px] text-slate-500">12개월 침체확률</div>
                <div className="text-xl font-bold text-amber-700 tabular-nums">
                  {Math.round(macro.recession_probability * 100)}%
                </div>
              </div>
            </div>

            <div className="space-y-2.5">
              <div className="flex justify-between text-[10px] text-slate-400 font-mono px-0.5">
                <span>-1.0 (둔화/완화)</span>
                <span>0.0</span>
                <span>+1.0 (과열/긴축)</span>
              </div>
              {dims.map((d) => {
                const halfPct = Math.min(50, Math.abs(d.val) * 50);
                const pos = d.val >= 0;
                return (
                  <div key={d.label} className="text-[11px]">
                    <div className="flex justify-between text-slate-600 mb-1">
                      <span>{d.label}</span>
                      <span className={`font-mono font-bold tabular-nums ${pos ? 'text-blue-700' : 'text-rose-700'}`}>
                        {d.val > 0 ? `+${d.val.toFixed(2)}` : d.val.toFixed(2)}
                      </span>
                    </div>
                    <div className="relative h-2 bg-slate-100 rounded-full overflow-hidden">
                      <div className="absolute left-1/2 top-0 bottom-0 w-px bg-slate-300 z-10" />
                      {pos ? (
                        <div
                          className="absolute top-0 bottom-0 bg-blue-600 rounded-r-full"
                          style={{ left: '50%', width: `${halfPct}%` }}
                        />
                      ) : (
                        <div
                          className="absolute top-0 bottom-0 bg-rose-600 rounded-l-full"
                          style={{ left: `${50 - halfPct}%`, width: `${halfPct}%` }}
                        />
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Exhibit 8: CMA 7대 후보 모델 및 심사역 선정표 */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              주식·리츠 자산군 7대 CMA 모델 기대수익률 및 Judge 최종 심사 (Exhibit 8)
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              10년 장기 명목 기대수익률(%) · 6개 기초 모델과 신뢰도 가중 Auto-Blend 및 밸류에이션 심사(Judge) 결과
            </p>
          </div>
          <span className="text-[11px] px-2.5 py-1 rounded bg-blue-50 text-blue-700 border border-blue-200 font-semibold self-start sm:self-auto">
            LLM-as-Judge 프로토콜
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
              <tr>
                <th className="py-2.5 px-4">자산군 명칭</th>
                <th className="py-2.5 px-2 text-right">역사적 ERP</th>
                <th className="py-2.5 px-2 text-right">국면 조정</th>
                <th className="py-2.5 px-2 text-right">BL 균형</th>
                <th className="py-2.5 px-2 text-right">역고든</th>
                <th className="py-2.5 px-2 text-right">내재 ERP</th>
                <th className="py-2.5 px-2 text-right">Auto-Blend</th>
                <th className="py-2.5 px-2 text-right text-blue-700">Judge 최종</th>
                <th className="py-2.5 px-4 text-right">조정폭 (Δ)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-mono tabular-nums">
              {equityAssets.map((asset) => {
                const c = asset.candidates;
                const delta = asset.delta_vs_auto_blend;
                return (
                  <tr key={asset.asset_id} className="hover:bg-slate-50/80 transition">
                    <td className="py-2.5 px-4 font-sans font-semibold text-slate-900">
                      {asset.asset_name} <span className="font-mono text-[11px] text-slate-400">({asset.ticker})</span>
                    </td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.historical_erp}%</td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.regime_adjusted}%</td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.bl_equilibrium}%</td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.inverse_gordon}%</td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.implied_erp}%</td>
                    <td className="py-2 px-2 text-right text-slate-500">{asset.auto_blend_pct}%</td>
                    <td className="py-2 px-2 text-right font-bold text-blue-700">{asset.expected_return_pct}%</td>
                    <td className="py-2 px-4 text-right font-bold">
                      <span className={delta < 0 ? 'text-rose-700' : delta > 0 ? 'text-emerald-700' : 'text-slate-400'}>
                        {delta > 0 ? `+${delta.toFixed(1)}%p` : `${delta.toFixed(1)}%p`}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* CMA 심사역 자연어 감사 증적 */}
      <div className="bg-white border border-slate-200 rounded-lg p-5">
        <h3 className="text-sm font-bold text-slate-900">CMA 심사역 밸류에이션 조정 근거 (Audit Trail)</h3>
        <p className="text-xs text-slate-500 mt-0.5 mb-4">
          각 자산군 심사역이 [최소값, 최대값] 범위 내에서 고평가 멀티플을 보정한 공식 심사 기록
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {equityAssets.map((asset) => (
            <div key={asset.asset_id} className="p-3.5 rounded-md bg-slate-50 border border-slate-200 text-xs">
              <div className="flex items-center justify-between mb-1.5">
                <span className="font-bold text-slate-900">{asset.asset_name}</span>
                <span
                  className={`font-mono font-semibold tabular-nums whitespace-nowrap ${
                    asset.delta_vs_auto_blend < 0
                      ? 'text-rose-700'
                      : asset.delta_vs_auto_blend > 0
                        ? 'text-emerald-700'
                        : 'text-slate-600'
                  }`}
                >
                  최종 {asset.expected_return_pct}% (
                  {asset.delta_vs_auto_blend < 0
                    ? `${asset.delta_vs_auto_blend}%p 할인`
                    : asset.delta_vs_auto_blend > 0
                      ? `+${asset.delta_vs_auto_blend}%p 상향`
                      : '중립'}
                  )
                </span>
              </div>
              <p className="text-slate-600 text-[11px] leading-relaxed">{asset.rationale}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
