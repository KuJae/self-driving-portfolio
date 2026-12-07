import React, { useState } from 'react';
import { Award, ShieldAlert, Sliders, MessageSquareQuote, CheckCircle2, AlertCircle, GitCompareArrows, Layers } from 'lucide-react';
import type { PipelineResult } from '../types';
import { InfoTooltip } from './InfoTooltip';

interface VotingTabProps {
  data: PipelineResult;
}

export const VotingTab: React.FC<VotingTabProps> = ({ data }) => {
  const [selectedFilter, setSelectedFilter] = useState<string>('전체');
  const review = data.review_step;
  const ensembleComparison = data.ensemble_step.ensemble_comparison || [];

  const filteredRankings = review.rankings.filter((item) => {
    if (selectedFilter === '전체') return true;
    return item.category.includes(selectedFilter);
  });

  const top1 = review.rankings[0];
  const adv = review.rankings.find((r) => r.method_key === 'adversarial_diversifier');
  const scaledCount = review.rankings.filter((r) => r.vol_scaled).length;
  const compliantCount = review.rankings.filter((r) => r.is_compliant).length;
  const totalModels = review.rankings.length;
  const isNps = (data.mode || data.ips.mode) === 'nps';
  const topHighlightCutoff = isNps ? 4 : 5;

  return (
    <div className="space-y-6">
      {/* 동적 거버넌스 하이라이트 3단 요약 */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <div className="flex items-center gap-1.5 text-[11px] font-bold text-blue-700 uppercase tracking-wider mb-1">
            <Award className="h-3.5 w-3.5" />
            <span>동적 보르다 투표 1위</span>
          </div>
          <div className="text-sm font-bold text-slate-900">{top1?.name ?? '-'}</div>
          <p className="text-xs text-slate-600 mt-1 leading-relaxed tabular-nums">
            동료 투표 <strong className="text-emerald-700">+{top1?.vote}표</strong> · 종합 점수{' '}
            <strong className="text-slate-900">{top1?.composite_score.toFixed(3)}</strong>. {totalModels}개 모델 에이전트가 소속 학파 가정과 거시 국면을 기준으로 실시간 채점한 결과입니다.
          </p>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-4">
          <div className="flex items-center gap-1.5 text-[11px] font-bold text-emerald-700 uppercase tracking-wider mb-1">
            <Sliders className="h-3.5 w-3.5" />
            <span>타깃 변동성 매칭 (Vol Scaling)</span>
          </div>
          <div className="text-sm font-bold text-slate-900 tabular-nums">
            {scaledCount}개 저변동성 모델 재조정 · 적격 {compliantCount}/{review.rankings.length}
          </div>
          <p className="text-xs text-slate-600 mt-1 leading-relaxed tabular-nums">
            위험균형·CVaR 등 저변동성 모델을 레버리지 없이 IPS 변동성 밴드(
            <strong>[{data.ips.volatility_min}~{data.ips.volatility_max}%]</strong>)에 들어오도록, 원래 비중과의 추적오차가 가장 작은
            포트폴리오로 재조정했습니다. 이 과정에서 고변동 자산 비중이 늘어 원래 비중 구조는 달라집니다.
          </p>
        </div>

        {adv ? (
          <div className="bg-white border border-slate-200 rounded-lg p-4">
            <div className="flex items-center gap-1.5 text-[11px] font-bold text-rose-700 uppercase tracking-wider mb-1">
              <ShieldAlert className="h-3.5 w-3.5" />
              <span>적대적 분산 에이전트 (소수의견)</span>
            </div>
            <div className="text-sm font-bold text-slate-900 tabular-nums">
              동료 투표 {adv.vote}표 · 변동성 {adv.volatility.toFixed(1)}% ({adv.is_compliant ? '적격' : 'IPS 제외'})
            </div>
            <p className="text-xs text-slate-600 mt-1 leading-relaxed">
              집단사고(Groupthink)를 견제하기 위해 컨센서스와 의도적으로 직교(Orthogonal)하도록 설계되었으며,{' '}
              {adv.is_compliant
                ? 'IPS 한도 충족으로 최종 앙상블에 직교 헤지 비중으로 편입되었습니다.'
                : 'IPS 한도 초과로 최종 앙상블에서 제외되고 이사회 반대의견에 기록되었습니다.'}
            </p>
          </div>
        ) : (
          <div className="bg-white border border-slate-200 rounded-lg p-4">
            <div className="flex items-center gap-1.5 text-[11px] font-bold text-indigo-700 uppercase tracking-wider mb-1">
              <Award className="h-3.5 w-3.5" />
              <span>국민연금 실무 모드 (핵심 {totalModels}모델)</span>
            </div>
            <div className="text-sm font-bold text-slate-900">
              4대 패밀리 + TPA · 적대적 분산기 정예 심의
            </div>
            <p className="text-xs text-slate-600 mt-1 leading-relaxed">
              기준포트폴리오(65/35)·동일가중·MVO·블랙-리터만·위험균형·CVaR·TPA·적대적 분산기 {totalModels}개 핵심 모델의 가정과 결과를 비교합니다.
            </p>
          </div>
        )}
      </div>

      {/* 동적 보르다 투표 리더보드 */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              전략 심의: 동적 수정 보르다 카운트(Modified Borda Count) 투표 결과 (Exhibit 9)
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              종합 점수 = 55% 동료 에이전트 동적 보르다 투표(
              {isNps ? 'Top-3 +3~+1점, Bottom-1 -1점' : 'Top-5 +5~+1점, Bottom-1 -2점'}) + 45% CRO 정량 지표 점수
            </p>
            {review.diversity_note && (
              <div className="mt-1.5 inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200 text-[11px] font-medium">
                <CheckCircle2 className="h-3 w-3 text-emerald-600 flex-shrink-0" />
                <span>{review.diversity_note}</span>
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-1">
            {['전체', '휴리스틱', '수익률최적화', '위험구조화', '비전통적'].map((filter) => (
              <button
                key={filter}
                type="button"
                onClick={() => setSelectedFilter(filter)}
                className={`px-2.5 py-1 text-xs rounded-md font-medium transition whitespace-nowrap ${
                  selectedFilter === filter
                    ? 'bg-[#051C2C] text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {filter}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
              <tr>
                <th className="py-2.5 px-3 text-center">순위</th>
                <th className="py-2.5 px-3">최적화 모델명</th>
                <th className="py-2.5 px-3">패밀리 분류</th>
                <th className="py-2.5 px-2 text-right">보르다 득표</th>
                <th className="py-2.5 px-2 text-right">CRO 정량</th>
                <th className="py-2.5 px-2 text-right">종합 점수</th>
                <th className="py-2.5 px-2 text-right">샤프</th>
                <th className="py-2.5 px-2 text-right">
                  <span className="inline-flex items-center justify-end">
                    <span>변동성</span>
                    <InfoTooltip text="하단 파란 수치는 Vol Scaling 적용 전 원시(Raw) 변동성입니다." />
                  </span>
                </th>
                <th className="py-2.5 px-2 text-right">유효 N</th>
                <th className="py-2.5 px-3 text-center">IPS 적격</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredRankings.map((item) => {
                const isTop = item.rank <= topHighlightCutoff;
                const isBottom = item.vote < 0;
                return (
                  <tr
                    key={item.method_key}
                    className={`hover:bg-slate-50 transition ${
                      isTop ? 'bg-blue-50/40' : isBottom ? 'bg-rose-50/40' : ''
                    }`}
                  >
                    <td className="py-2.5 px-3 text-center font-mono tabular-nums">
                      <span
                        className={`inline-flex items-center justify-center w-5 h-5 rounded text-[11px] font-bold ${
                          item.rank === 1
                            ? 'bg-[#051C2C] text-white'
                            : item.rank <= 3
                              ? 'bg-blue-100 text-blue-800'
                              : 'text-slate-500'
                        }`}
                      >
                        {item.rank}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 font-semibold text-slate-900">
                      <div className="flex items-center gap-1.5 flex-wrap">
                        <span>{item.name}</span>
                        {isTop && (
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-blue-100 text-blue-800 font-semibold whitespace-nowrap">
                            Top {topHighlightCutoff}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="py-2.5 px-3 text-slate-600">{item.category}</td>
                    <td
                      className={`py-2.5 px-2 text-right font-mono font-bold tabular-nums ${
                        item.vote > 0 ? 'text-emerald-700' : item.vote < 0 ? 'text-rose-700' : 'text-slate-400'
                      }`}
                    >
                      {item.vote > 0 ? `+${item.vote}` : item.vote}
                    </td>
                    <td className="py-2.5 px-2 text-right font-mono text-slate-600 tabular-nums">
                      {item.metric_score.toFixed(3)}
                    </td>
                    <td className="py-2.5 px-2 text-right font-mono font-bold text-blue-700 tabular-nums">
                      {item.composite_score.toFixed(3)}
                    </td>
                    <td className="py-2.5 px-2 text-right font-mono text-slate-700 tabular-nums">
                      {item.sharpe.toFixed(2)}
                    </td>
                    <td className="py-2.5 px-2 text-right font-mono text-slate-700 tabular-nums">
                      <span>{item.volatility.toFixed(1)}%</span>
                      {item.vol_scaled && item.raw_volatility !== undefined && (
                        <span className="block text-[10px] text-blue-600 whitespace-nowrap">
                          원시 {item.raw_volatility.toFixed(1)}%→매칭
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 px-2 text-right font-mono text-slate-600 tabular-nums">
                      {item.effective_n}
                    </td>
                    <td className="py-2.5 px-3 text-center">
                      {item.is_compliant ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-600 inline" />
                      ) : (
                        <AlertCircle className="h-4 w-4 text-rose-600 inline" />
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Stage 6 CIO 앙상블 기법 비교 표 (4대 결합 기법 비교) */}
      {ensembleComparison.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200">
            <div className="flex items-center gap-1.5 text-[11px] font-bold text-blue-700 uppercase tracking-wider mb-0.5">
              <Layers className="h-3.5 w-3.5" />
              <span>Stage 6 · CIO Ensemble Method Comparison</span>
            </div>
            <h3 className="text-sm font-bold text-slate-900">
              CIO 앙상블 결합 기법별 성과 비교 및 최종 선택 근거 (Section 3.6)
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              동일한 IPS 적격 후보 풀에 4가지 앙상블 가중 규칙을 적용해 위험-수익 및 추적오차 통제력을 비교합니다.
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                <tr>
                  <th className="py-2.5 px-4">앙상블 결합 기법</th>
                  <th className="py-2.5 px-2.5 text-right">기대수익</th>
                  <th className="py-2.5 px-2.5 text-right">연 변동성</th>
                  <th className="py-2.5 px-2.5 text-right">샤프</th>
                  <th className="py-2.5 px-2.5 text-right">트래킹에러</th>
                  <th className="py-2.5 px-2.5 text-right">유효 N</th>
                  <th className="py-2.5 px-2.5 text-right">예상 MDD</th>
                  <th className="py-2.5 px-4">채택 및 비교 근거</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 tabular-nums">
                {ensembleComparison.map((e) => (
                  <tr key={e.key} className={e.is_selected ? 'bg-blue-50/60' : 'hover:bg-slate-50'}>
                    <td className="py-2.5 px-4 font-semibold text-slate-900 whitespace-nowrap">
                      <div className="flex items-center gap-1.5">
                        <span>{e.name}</span>
                        {e.is_selected && (
                          <span className="px-1.5 py-0.5 rounded bg-[#051C2C] text-white text-[10px] font-bold">
                            최종 채택
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="py-2 px-2.5 text-right font-mono font-semibold text-slate-900">{e.expected_return_pct.toFixed(2)}%</td>
                    <td className="py-2 px-2.5 text-right font-mono text-slate-700">{e.volatility_pct.toFixed(2)}%</td>
                    <td className="py-2 px-2.5 text-right font-mono font-bold text-blue-700">{e.sharpe_ratio.toFixed(3)}</td>
                    <td className="py-2 px-2.5 text-right font-mono text-slate-700">{e.tracking_error_pct.toFixed(2)}%</td>
                    <td className="py-2 px-2.5 text-right font-mono text-slate-600">{e.effective_n.toFixed(1)}</td>
                    <td className="py-2 px-2.5 text-right font-mono text-rose-700">{e.max_drawdown_est_pct.toFixed(2)}%</td>
                    <td className="py-2 px-4 text-[11px] text-slate-600">{e.rationale}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Stage 5 상위안 피어 리뷰 피드백 수정(Revision) 전/후 비교 */}
      {review.revision_summary && review.revision_summary.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200">
            <div className="flex items-center gap-1.5 text-[11px] font-bold text-emerald-700 uppercase tracking-wider mb-0.5">
              <GitCompareArrows className="h-3.5 w-3.5" />
              <span>Stage 5 · Peer-Review Revision Impact</span>
            </div>
            <h3 className="text-sm font-bold text-slate-900">
              상위 후보안 피어 리뷰 피드백 수정(Revision) 전/후 비교
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              동료 에이전트의 추적오차·집중도 지적을 반영해 상위 후보를 1회 보정(Revision)했을 때의 지표 변화 (개선·악화 모두 표시)
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                <tr>
                  <th className="py-2.5 px-4">상위 후보 모델</th>
                  <th className="py-2.5 px-3">피드백 반영 내용</th>
                  <th className="py-2.5 px-2.5 text-right">트래킹에러 (전 → 후)</th>
                  <th className="py-2.5 px-2.5 text-right">유효 N (전 → 후)</th>
                  <th className="py-2.5 px-4 text-right">샤프 (전 → 후)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 tabular-nums">
                {review.revision_summary.map((rev) => (
                  <tr key={rev.method_key} className="hover:bg-slate-50">
                    <td className="py-2.5 px-4 font-semibold text-slate-900 whitespace-nowrap">{rev.name}</td>
                    <td className="py-2.5 px-3 text-[11px] text-slate-600">{rev.revision_note}</td>
                    <td className="py-2.5 px-2.5 text-right font-mono text-slate-700 whitespace-nowrap">
                      {rev.before.tracking_error.toFixed(2)}% →{' '}
                      <strong className={rev.after.tracking_error <= rev.before.tracking_error ? 'text-emerald-700' : 'text-slate-900'}>
                        {rev.after.tracking_error.toFixed(2)}%
                      </strong>
                    </td>
                    <td className="py-2.5 px-2.5 text-right font-mono text-slate-700 whitespace-nowrap">
                      {rev.before.effective_n.toFixed(1)} →{' '}
                      <strong className={rev.after.effective_n >= rev.before.effective_n ? 'text-emerald-700' : 'text-slate-900'}>
                        {rev.after.effective_n.toFixed(1)}
                      </strong>
                    </td>
                    <td className="py-2.5 px-4 text-right font-mono text-slate-700 whitespace-nowrap">
                      {rev.before.sharpe.toFixed(3)} → <strong className="text-blue-700">{rev.after.sharpe.toFixed(3)}</strong>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 4대 패밀리 수리적 가정 요약 */}
      {review.family_assumptions && (
        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <h3 className="text-sm font-bold text-slate-900">
            4대 포트폴리오 패밀리별 수리적 가정 및 파이프라인 역할
          </h3>
          <p className="text-xs text-slate-500 mt-0.5 mb-4">
            기대수익률(μ)과 공분산(Σ)의 추정 오차를 다루는 4가지 서로 다른 투자 철학을 동일 무대에서 비교 검증합니다.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {review.family_assumptions.map((fam, idx) => (
              <div key={idx} className="p-3.5 rounded-md bg-slate-50 border border-slate-200 text-xs space-y-1.5">
                <div className="font-bold text-[#051C2C]">{fam.family}</div>
                <div className="text-slate-700">
                  <span className="font-semibold text-slate-500">핵심 가정: </span>
                  {fam.core_assumption}
                </div>
                <div className="text-slate-600">
                  <span className="font-semibold text-slate-500">주요 모델: </span>
                  {fam.key_models}
                </div>
                <div className="text-blue-800 font-medium">
                  <span className="font-semibold text-slate-500">시스템 역할: </span>
                  {fam.role_in_pipeline}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 정식 베이지안 블랙-리터만 가정 표 */}
      {data.pc_step.black_litterman_assumptions && (
        <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200">
            <h3 className="text-sm font-bold text-slate-900 inline-flex items-center">
              <span>블랙-리터만(Black-Litterman) 정식 베이지안 가정 검증 (Π · Q · Ω)</span>
              <InfoTooltip text="Π는 벤치마크 시장균형 역산 수익률, Q는 2단계 CMA Judge 전망, Ω는 6개 CMA 모델 간 의견 분산도(불확실성)입니다." />
            </h3>
            <p className="text-xs text-slate-500 mt-0.5 tabular-nums">
              위험회피계수 δ={data.pc_step.black_litterman_assumptions.delta} · 스케일링 τ=
              {data.pc_step.black_litterman_assumptions.tau} ·{' '}
              {isNps ? '국민연금 기준포트폴리오(65/35)' : '시장 균형(60/40)'}과 에이전트 전망(Q)의 베이지안 사후 결합 결과
            </p>
          </div>
          <div className="overflow-x-auto max-h-80 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                <tr>
                  <th className="py-2.5 px-4">티커</th>
                  <th className="py-2.5 px-3">자산군명</th>
                  <th className="py-2.5 px-2 text-right">시장균형(w_mkt)</th>
                  <th className="py-2.5 px-2 text-right">사전균형(Π)</th>
                  <th className="py-2.5 px-2 text-right">에이전트전망(Q)</th>
                  <th className="py-2.5 px-2 text-right">전망불확실성(Ω)</th>
                  <th className="py-2.5 px-2 text-right">사후수익률(μ_BL)</th>
                  <th className="py-2.5 px-4 text-right">BL 최종비중</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono tabular-nums">
                {data.pc_step.black_litterman_assumptions.per_asset.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50 transition">
                    <td className="py-2 px-4 font-semibold text-blue-700">{a.ticker}</td>
                    <td className="py-2 px-3 font-sans font-medium text-slate-900">{a.name}</td>
                    <td className="py-2 px-2 text-right text-slate-500">{a.market_weight_pct.toFixed(1)}%</td>
                    <td className="py-2 px-2 text-right text-slate-700">{a.pi_prior_pct.toFixed(2)}%</td>
                    <td className="py-2 px-2 text-right text-amber-700 font-semibold">{a.q_view_pct.toFixed(2)}%</td>
                    <td className="py-2 px-2 text-right text-slate-500">±{a.view_uncertainty_pct.toFixed(2)}%</td>
                    <td className="py-2 px-2 text-right text-emerald-700 font-semibold">{a.mu_bl_pct.toFixed(2)}%</td>
                    <td className="py-2 px-4 text-right font-bold text-slate-900">{a.bl_weight_pct.toFixed(2)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 에이전트 상호 피어 리뷰 피드 */}
      <div className="bg-white border border-slate-200 rounded-lg p-5">
        <div className="flex items-center gap-2 mb-1">
          <MessageSquareQuote className="h-4 w-4 text-blue-700" />
          <h3 className="text-sm font-bold text-slate-900">
            에이전트 상호 피어 리뷰 피드 (총 {review.total_reviews_count}건 중 발췌)
          </h3>
        </div>
        <p className="text-xs text-slate-500 mb-4">
          투표 전 각 에이전트가 동일 패밀리 1건, 이종 패밀리 1건의 후보안을 교차 검증한 감사 기록
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {review.peer_reviews.slice(0, 6).map((rev, idx) => (
            <div key={idx} className="p-3.5 rounded-md bg-slate-50 border border-slate-200 text-xs">
              <div className="flex items-center justify-between gap-2 mb-1.5">
                <span className="font-bold text-slate-900 truncate">{rev.reviewer}</span>
                <span className="px-1.5 py-0.5 rounded bg-white border border-slate-200 text-slate-600 text-[10px] flex-shrink-0">
                  {rev.review_type.split(' (')[0]}
                </span>
              </div>
              <div className="text-slate-500 text-[11px] mb-1.5">
                대상: <span className="text-slate-800 font-semibold">{rev.target}</span>
              </div>
              <p className="text-slate-600 text-[11px] leading-relaxed border-t border-slate-200 pt-1.5">
                "{rev.comment}"
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
