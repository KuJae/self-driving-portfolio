import React, { useState } from 'react';
import { Scale, Database, RefreshCw, Grid3X3 } from 'lucide-react';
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

type AssetFilter = 'equity' | 'bond' | 'real_cash' | 'all';

const corrBgColor = (v: number): string => {
  if (v >= 0.999) return 'rgba(15, 23, 42, 0.12)';
  if (v >= 0) {
    const alpha = Math.min(v, 1) * 0.38 + 0.04;
    return `rgba(29, 78, 216, ${alpha.toFixed(2)})`;
  }
  const alpha = Math.min(Math.abs(v), 1) * 0.38 + 0.04;
  return `rgba(220, 38, 38, ${alpha.toFixed(2)})`;
};

export const CmaTab: React.FC<CmaTabProps> = ({ data, isRunning, onSelectScenario }) => {
  const [assetFilter, setAssetFilter] = useState<AssetFilter>('equity');
  const [corrMode, setCorrMode] = useState<'shrunk' | 'raw'>('shrunk');

  const cmas = data.cma_step.cmas;
  const macro = data.macro_step;
  const cov = data.covariance_step;
  const allAssets = Object.values(cmas);
  const isNps = (data.mode || data.ips.mode) === 'nps';

  const filteredAssets = allAssets.filter((a) => {
    if (assetFilter === 'equity') return a.category === '주식' || a.asset_id === 'reits';
    if (assetFilter === 'bond') return a.category === '채권';
    if (assetFilter === 'real_cash') return a.category === '실물자산' || a.category === '현금';
    return true;
  });

  const activeScenario = macro.scenario_id || 'fred_live';
  const fredList = macro.fred_indicators ? Object.values(macro.fred_indicators) : [];
  const krList = macro.kr_indicators ? Object.values(macro.kr_indicators) : [];

  const dims = [
    { label: '성장 모멘텀 (GDP · 고용)', val: macro.dimension_scores.growth },
    { label: '물가 압력 (CPI 인플레)', val: macro.dimension_scores.inflation },
    { label: '통화정책 (금리 기조)', val: macro.dimension_scores.monetary_policy },
    { label: '금융시장 여건 (신용·환율)', val: macro.dimension_scores.financial_conditions },
  ];

  const corrMatrix = corrMode === 'shrunk' ? cov.shrunk_corr_list : cov.raw_corr_list;
  const corrLabels = cov.asset_labels || [];

  return (
    <div className="space-y-6">
      {/* 거시 시나리오 시뮬레이터 & 미국 FRED + 한국 거시 지표 바 */}
      <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs">
            <Database className="h-4 w-4 text-emerald-600 flex-shrink-0" />
            <span className="font-bold text-slate-900">
              거시 시나리오 시뮬레이터 ({isNps ? '미국 FRED + 한국 거시지표 · Stage 1~6 전체 연동' : 'FRED 실데이터 · Stage 1~6 전체 연동'})
            </span>
            {macro.fred_fetched_at && (
              <span className="text-[11px] text-slate-400 font-mono">기준일 {macro.fred_fetched_at}</span>
            )}
          </div>
          {isRunning && (
            <span className="inline-flex items-center gap-1 text-xs text-blue-700 font-medium">
              <RefreshCw className="h-3.5 w-3.5 animate-spin" />
              Stage 1~6 전체 재계산 중...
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
          <div className="pt-2 border-t border-slate-100 space-y-2">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
              글로벌 · 미국 거시 지표 (FRED)
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2">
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
          </div>
        )}

        {isNps && krList.length > 0 && (
          <div className="pt-2 border-t border-slate-100 space-y-2">
            <div className="flex flex-wrap items-baseline justify-between gap-x-3">
              <div className="text-[10px] font-bold uppercase tracking-wider text-indigo-600">
                한국 거시 지표 (국민연금 KRW 모드 · 한은 기준금리 · 국내 CPI · 원/달러 · 한미 금리차)
              </div>
              {macro.kr_source && (
                <span className="text-[10px] text-indigo-500/80 font-mono">
                  출처: {macro.kr_source}{macro.kr_fetched_at ? ` · 수집 ${macro.kr_fetched_at}` : ''}
                </span>
              )}
            </div>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-2">
              {krList.map((ind) => (
                <div key={ind.series_id} className="px-2.5 py-2 rounded bg-indigo-50/50 border border-indigo-200/70 text-[11px]">
                  <div className="text-indigo-900/70 truncate" title={ind.label}>{ind.label}</div>
                  <div className="flex items-baseline justify-between mt-0.5 tabular-nums">
                    <span className="font-mono font-bold text-indigo-950 text-xs">
                      {ind.unit === '원' ? `${ind.value.toLocaleString()}원` : `${ind.value}${ind.unit}`}
                    </span>
                    <span className="font-mono text-[10px] text-indigo-500">{ind.as_of}</span>
                  </div>
                </div>
              ))}
            </div>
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

      {/* Exhibit 8: 전 자산군 7대 CMA 모델 (6개 기초 모델 + Auto-Blend + Judge 최종) */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              Stage 2 · 전 자산군 7대 CMA 모델 기대수익률 및 Judge 최종 심사 (Exhibit 8)
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              10년 장기 명목 기대수익률(%) · 6개 기초 모델(역사적·국면·BL·역고든·내재·서베이) + 7번째 Auto-Blend → Judge 심사
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            {([
              { id: 'equity', label: '주식·리츠' },
              { id: 'bond', label: '채권군' },
              { id: 'real_cash', label: '실물·현금' },
              { id: 'all', label: `전체 (${allAssets.length})` },
            ] as const).map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setAssetFilter(tab.id)}
                className={`px-2.5 py-1 rounded-md text-xs font-medium transition whitespace-nowrap ${
                  assetFilter === tab.id
                    ? 'bg-[#051C2C] text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
              <tr>
                <th className="py-2.5 px-4">자산군 명칭</th>
                <th className="py-2.5 px-2 text-right">1.역사적</th>
                <th className="py-2.5 px-2 text-right">2.국면조정</th>
                <th className="py-2.5 px-2 text-right">3.BL균형</th>
                <th className="py-2.5 px-2 text-right">4.역고든/캐리</th>
                <th className="py-2.5 px-2 text-right">5.내재모형</th>
                <th className="py-2.5 px-2 text-right">6.서베이</th>
                <th className="py-2.5 px-2 text-right">7.Auto-Blend</th>
                <th className="py-2.5 px-2 text-right text-blue-700">Judge 최종</th>
                <th className="py-2.5 px-4 text-right">조정폭 (Δ)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-mono tabular-nums">
              {filteredAssets.map((asset) => {
                const c = asset.candidates;
                const delta = asset.delta_vs_auto_blend;
                return (
                  <tr key={asset.asset_id} className="hover:bg-slate-50/80 transition">
                    <td className="py-2.5 px-4 font-sans font-semibold text-slate-900 whitespace-nowrap">
                      {asset.asset_name} <span className="font-mono text-[11px] text-slate-400">({asset.ticker})</span>
                    </td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.historical_erp}%</td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.regime_adjusted}%</td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.bl_equilibrium}%</td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.inverse_gordon}%</td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.implied_erp}%</td>
                    <td className="py-2 px-2 text-right text-slate-600">{c.survey_analyst}%</td>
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

      {/* CMA 심사역 자연어 감사 증적 (선택된 자산군 필터 연동) */}
      <div className="bg-white border border-slate-200 rounded-lg p-5">
        <h3 className="text-sm font-bold text-slate-900">CMA 심사역 밸류에이션·거시 조정 근거 (Audit Trail)</h3>
        <p className="text-xs text-slate-500 mt-0.5 mb-4">
          각 자산군 심사역이 [최소값, 최대값] 범위 내에서 밸류에이션·듀레이션·거시 국면을 보정한 공식 심사 기록
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {filteredAssets.map((asset) => (
            <div key={asset.asset_id} className="p-3.5 rounded-md bg-slate-50 border border-slate-200 text-xs">
              <div className="flex items-center justify-between gap-2 mb-1.5">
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

      {/* Stage 3: 공분산 추정 및 상관행렬 히트맵 (OAS / Ledoit-Wolf Shrinkage) */}
      {corrMatrix && corrLabels.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
            <div>
              <div className="flex items-center gap-1.5 text-[11px] font-bold text-blue-700 uppercase tracking-wider mb-0.5">
                <Grid3X3 className="h-3.5 w-3.5" />
                <span>Stage 3 · Covariance & Correlation Matrix</span>
              </div>
              <h3 className="text-sm font-bold text-slate-900">
                자산군 간 상관행렬 히트맵 (Ledoit-Wolf 수축 δ*={cov.shrinkage_intensity.toFixed(2)}
                {cov.shrinkage_estimated ? ' 표본 추정' : ' 기본값'} · 국면 스트레스 {cov.regime_stress_factor.toFixed(2)}x)
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">{cov.narrative}</p>
            </div>

            <div className="flex items-center gap-2 self-start lg:self-auto">
              <div className="inline-flex rounded-md bg-slate-100 p-0.5 border border-slate-200 text-xs font-medium">
                <button
                  type="button"
                  onClick={() => setCorrMode('shrunk')}
                  className={`px-2.5 py-1 rounded transition ${
                    corrMode === 'shrunk' ? 'bg-[#051C2C] text-white' : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  수축 후 (Shrunk)
                </button>
                <button
                  type="button"
                  onClick={() => setCorrMode('raw')}
                  className={`px-2.5 py-1 rounded transition ${
                    corrMode === 'raw' ? 'bg-[#051C2C] text-white' : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  수축 전 (Raw)
                </button>
              </div>
            </div>
          </div>

          <div className="px-5 py-3 bg-slate-50 border-b border-slate-200 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs tabular-nums">
            <div>
              <span className="text-slate-500 block text-[11px]">조건수 (수축 전 → 후)</span>
              <strong className="font-mono text-slate-900">
                {cov.cond_number_raw?.toLocaleString() ?? '-'} →{' '}
                <span className="text-emerald-700">{cov.cond_number_shrunk?.toLocaleString() ?? '-'}</span>
              </strong>
            </div>
            <div>
              <span className="text-slate-500 block text-[11px]" title="상수상관 타깃으로 수축하므로 평균 상관은 그대로 두고, 평균에서 멀리 떨어진 상관계수만 평균 쪽으로 당깁니다.">
                평균 상관계수 (전 → 후 · 평균 유지)
              </span>
              <strong className="font-mono text-slate-900">
                {cov.avg_corr_raw?.toFixed(3) ?? '-'} → {cov.avg_corr_shrunk?.toFixed(3) ?? '-'}
              </strong>
            </div>
            <div>
              <span className="text-slate-500 block text-[11px]">국면 변동성 스트레스</span>
              <strong className="font-mono text-blue-700">{cov.regime_stress_factor.toFixed(2)}배</strong>
            </div>
            <div>
              <span className="text-slate-500 block text-[11px]">반영 환헤지 비율</span>
              <strong className="font-mono text-slate-900">
                {isNps ? `${cov.fx_hedge_pct ?? data.ips.fx_hedge_ratio ?? 50}% (KRW 환산)` : 'USD 기준'}
              </strong>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-center text-[10px] font-mono tabular-nums border-collapse">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                <tr>
                  <th className="py-2 px-2.5 text-left sticky left-0 bg-slate-50 z-10 border-r border-slate-200">티커 (σ)</th>
                  {corrLabels.map((lbl) => (
                    <th key={lbl.id} className="py-2 px-1.5 font-semibold whitespace-nowrap" title={lbl.name}>
                      {lbl.ticker.replace('.KS', '')}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {corrLabels.map((rowLbl, rIdx) => (
                  <tr key={rowLbl.id}>
                    <td
                      className="py-1.5 px-2.5 text-left font-semibold text-slate-800 sticky left-0 bg-white border-r border-slate-200 z-10 whitespace-nowrap"
                      title={rowLbl.name}
                    >
                      {rowLbl.ticker.replace('.KS', '')}{' '}
                      <span className="text-[9px] text-slate-400 font-normal">({rowLbl.vol_pct}%)</span>
                    </td>
                    {corrMatrix[rIdx].map((val, cIdx) => (
                      <td
                        key={cIdx}
                        className={`py-1.5 px-1 ${rIdx === cIdx ? 'font-bold text-slate-900' : val < 0 ? 'text-rose-900' : 'text-slate-800'}`}
                        style={{ backgroundColor: corrBgColor(val) }}
                        title={`${rowLbl.ticker} × ${corrLabels[cIdx]?.ticker}: ${val.toFixed(2)}`}
                      >
                        {val.toFixed(2)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
