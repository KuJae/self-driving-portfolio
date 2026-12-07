import React, { useState } from 'react';
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  ZAxis,
  CartesianGrid,
  ReferenceArea,
  Legend,
} from 'recharts';
import { CheckCircle2, ShieldCheck, ShieldAlert, History, ChevronDown, ChevronUp } from 'lucide-react';
import type { PipelineResult, RunHistoryEntry } from '../types';
import { InfoTooltip } from './InfoTooltip';
import { PipelineVisualizer } from './PipelineVisualizer';

interface OverviewTabProps {
  data: PipelineResult;
  activeStage: number;
  onSelectStage: (stage: number) => void;
  runHistory?: RunHistoryEntry[];
}

const CATEGORY_COLORS: Record<string, string> = {
  주식: '#1D4ED8',
  채권: '#059669',
  실물자산: '#D97706',
  현금: '#64748B',
};

const LIGHT_TOOLTIP = {
  backgroundColor: '#FFFFFF',
  borderColor: '#CBD5E1',
  borderRadius: '6px',
  fontSize: '12px',
  color: '#0F172A',
  boxShadow: '0 4px 12px rgba(15, 23, 42, 0.08)',
};

export const OverviewTab: React.FC<OverviewTabProps> = ({ data, activeStage, onSelectStage, runHistory = [] }) => {
  const [metaOpen, setMetaOpen] = useState(false);
  const fp = data.ensemble_step.final_portfolio;
  const exp = fp.category_exposures;
  const comp = fp.benchmark_comparison;
  const isNps = (data.mode || data.ips.mode) === 'nps';
  const bmShort = isNps ? '기준 65/35' : '60/40 BM';

  // 벤치마크 대분류 비중 집계 (asset_breakdown의 bench_weight_pct 합산)
  const benchCat = { 주식: 0, 채권: 0, 실물자산: 0, 현금: 0 };
  fp.asset_breakdown.forEach((a) => {
    if (a.category in benchCat) {
      benchCat[a.category as keyof typeof benchCat] += a.bench_weight_pct;
    }
  });

  const categoryRows = [
    { name: '주식군 (Equity)', key: '주식', value: exp.equity, bench: benchCat['주식'], color: CATEGORY_COLORS['주식'] },
    { name: '채권군 (Fixed Income)', key: '채권', value: exp.fixed_income, bench: benchCat['채권'], color: CATEGORY_COLORS['채권'] },
    { name: '실물자산 (Real Assets)', key: '실물자산', value: exp.real_assets, bench: benchCat['실물자산'], color: CATEGORY_COLORS['실물자산'] },
    { name: '현금 버퍼 (Cash)', key: '현금', value: exp.cash, bench: benchCat['현금'], color: CATEGORY_COLORS['현금'] },
  ];

  // 위험-수익 산점도 데이터 (개별 후보 모델 vs 벤치마크 vs 최종 SAA)
  const candidatePoints = data.cro_reports
    ? Object.values(data.cro_reports)
        .filter((r) => r.method_key !== 'market_cap')
        .map((r) => ({
          name: r.name,
          vol: r.volatility,
          ret: r.expected_return,
          sharpe: r.sharpe_ratio,
          z: 65,
        }))
    : [];

  const benchmarkPoint = [
    {
      name: comp.benchmark_name,
      vol: comp.bench_volatility_pct,
      ret: comp.bench_return_pct,
      sharpe: comp.bench_sharpe,
      z: 140,
    },
  ];

  const finalPoint = [
    {
      name: '최종 SAA (CIO 앙상블)',
      vol: fp.volatility_pct,
      ret: fp.expected_return_pct,
      sharpe: fp.sharpe_ratio,
      z: 200,
    },
  ];

  const allVols = [...candidatePoints, ...benchmarkPoint, ...finalPoint].map((p) => p.vol);
  const allRets = [...candidatePoints, ...benchmarkPoint, ...finalPoint].map((p) => p.ret);
  const minVolX = Math.max(0, Math.floor(Math.min(...allVols, data.ips.volatility_min) - 1));
  const maxVolX = Math.ceil(Math.max(...allVols, data.ips.volatility_max) + 1);
  const minRetY = Math.floor((Math.min(...allRets) - 0.5) * 2) / 2;
  const maxRetY = Math.ceil((Math.max(...allRets) + 0.5) * 2) / 2;

  const realReturn = fp.expected_return_pct - data.ips.cpi_estimate;
  const targetNominal = data.ips.cpi_estimate + data.ips.target_real_return;
  const riskyWeight = exp.equity + exp.real_assets;
  const approved = data.governance?.status !== 'escalated';
  const sampleMonths = data.covariance_step?.sample_months ?? 161;

  return (
    <div className="space-y-5">
      {/* 접이식 6단계 파이프라인 상태 요약 바 */}
      <PipelineVisualizer data={data} activeStage={activeStage} onSelectStage={onSelectStage} />

      {/* 1계층: 핵심 4대 성과 KPI */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="grid grid-cols-2 lg:grid-cols-4 divide-y lg:divide-y-0 lg:divide-x divide-slate-200">
          <div className="p-4">
            <div className="text-[11px] font-medium text-slate-500 inline-flex items-center">
              <span>예상 명목수익률 (10년 CMA)</span>
              <InfoTooltip text={`실질수익률은 IPS의 장기 물가 가정(${data.ips.cpi_estimate}%)을 뺀 값입니다. 최신 국내 CPI는 '거시 국면 · CMA' 탭에서 확인할 수 있습니다.`} />
            </div>
            <div className="text-2xl font-bold text-[#0F172A] tabular-nums mt-1">{fp.expected_return_pct.toFixed(2)}%</div>
            <div className={`text-[11px] mt-1 tabular-nums ${fp.expected_return_pct >= targetNominal ? 'text-emerald-700 font-medium' : 'text-slate-500'}`}>
              실질 +{realReturn.toFixed(2)}% · IPS 목표 {targetNominal.toFixed(1)}%
            </div>
          </div>

          <div className="p-4">
            <div className="text-[11px] font-medium text-slate-500">사전 연간변동성 (Ex-ante σ)</div>
            <div className="text-2xl font-bold text-[#0F172A] tabular-nums mt-1">{fp.volatility_pct.toFixed(2)}%</div>
            <div className="text-[11px] text-slate-500 mt-1 tabular-nums">
              IPS 허용 밴드 [{data.ips.volatility_min}% ~ {data.ips.volatility_max}%]
            </div>
          </div>

          <div className="p-4">
            <div className="text-[11px] font-medium text-slate-500 inline-flex items-center">
              <span>샤프 지수 (Sharpe Ratio)</span>
              <InfoTooltip text={`사전(Ex-ante) 샤프 = (기대수익률 − 무위험수익률 ${fp.risk_free_pct ?? (isNps ? 3.2 : 3.7)}%) ÷ 사전 변동성. 실현 샤프는 '실데이터 백테스트' 탭에 있습니다.`} />
            </div>
            <div className="text-2xl font-bold text-blue-700 tabular-nums mt-1">{fp.sharpe_ratio.toFixed(3)}</div>
            <div className={`text-[11px] font-medium mt-1 tabular-nums ${fp.sharpe_ratio >= comp.bench_sharpe ? 'text-emerald-700' : 'text-slate-500'}`}>
              {bmShort} ({comp.bench_sharpe.toFixed(3)}) 대비 {fp.sharpe_ratio >= comp.bench_sharpe ? '우위' : '하회'}
            </div>
          </div>

          <div className="p-4">
            <div className="text-[11px] font-medium text-slate-500 inline-flex items-center">
              <span>예상 최대낙폭 (MDD)</span>
              <InfoTooltip text={`사전 변동성(σ)으로 추정한 위기 시 최대 손실 폭입니다 (${fp.mdd_rule ?? '-2.2σ 정규분포 근사'}). IPS 한도는 ${data.ips.max_drawdown_limit}% 이내입니다.`} />
            </div>
            <div className="text-2xl font-bold text-rose-700 tabular-nums mt-1">{fp.max_drawdown_est_pct.toFixed(2)}%</div>
            <div
              className={`text-[11px] font-medium mt-1 tabular-nums ${
                fp.max_drawdown_est_pct >= comp.bench_mdd_est_pct ? 'text-emerald-700' : 'text-slate-500'
              }`}
            >
              {bmShort} ({comp.bench_mdd_est_pct.toFixed(2)}%) 대비{' '}
              {Math.abs(fp.max_drawdown_est_pct - comp.bench_mdd_est_pct).toFixed(1)}%p{' '}
              {fp.max_drawdown_est_pct >= comp.bench_mdd_est_pct ? '얕음' : '깊음'}
            </div>
          </div>
        </div>

        {/* 2계층: 슬림 거버넌스 제약 상태 바 */}
        <div className="px-4 py-2.5 bg-slate-50 border-t border-slate-200 flex flex-wrap items-center justify-between gap-x-6 gap-y-2 text-xs">
          <div className="flex flex-wrap items-center gap-x-6 gap-y-1.5">
            <div className="flex items-center gap-1.5">
              <span className="text-slate-500 inline-flex items-center">
                트래킹 에러(TE)
                <InfoTooltip text="벤치마크 대비 포트폴리오 수익률이 벗어나는 상대적 이탈 위험(표준편차)입니다." />
              </span>
              <strong className="font-mono text-[#0F172A] tabular-nums">{fp.tracking_error_pct.toFixed(2)}%</strong>
              <span className="text-[11px] text-slate-400 tabular-nums">(한도 &lt;{data.ips.tracking_error_limit}%)</span>
            </div>

            <div className="flex items-center gap-1.5">
              <span className="text-slate-500 inline-flex items-center">
                유효 자산수 (비중 기준)
                <InfoTooltip text="비중 기준 = exp(−Σ w·ln w): 비중이 몇 개 자산에 고르게 퍼져 있는지. 위험기여 기준 = 같은 식을 위험기여도에 적용: 실제 위험이 몇 개 자산에서 나오는지. 위험기여 기준이 작을수록 소수 자산(예: 국내주식)에 위험이 몰려 있다는 뜻입니다." />
              </span>
              <strong className="font-mono text-[#0F172A] tabular-nums">{fp.effective_n}개</strong>
              <span className="text-[11px] text-slate-400 tabular-nums">(/ {fp.asset_breakdown.length}개)</span>
              {fp.effective_n_risk !== undefined && (
                <span className="text-[11px] text-slate-500 tabular-nums">
                  · 위험기여 기준 <strong className="font-mono text-[#0F172A]">{fp.effective_n_risk}개</strong>
                </span>
              )}
            </div>

            {isNps && (
              <div className="flex items-center gap-1.5">
                <span className="text-slate-500">전략적 환헤지</span>
                <strong className="font-mono text-indigo-700 tabular-nums">{data.ips.fx_hedge_ratio ?? 50}%</strong>
                <span className="text-[11px] text-slate-400">(해외 USD 자산 기준)</span>
              </div>
            )}
          </div>

          <div className="flex items-center gap-1.5">
            {approved ? (
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
            ) : (
              <ShieldAlert className="h-3.5 w-3.5 text-rose-600" />
            )}
            <span className="text-slate-500">후보 모델 IPS 적격:</span>
            <strong className="font-mono tabular-nums text-[#0F172A]">
              {data.governance?.eligible_count ?? '-'}/{data.governance?.candidate_count ?? '-'}개
            </strong>
            <span className="text-slate-300">·</span>
            <span className="text-slate-500">최종안 IPS:</span>
            <strong className={`tabular-nums ${data.governance?.final_check?.is_compliant !== false ? 'text-emerald-700' : 'text-rose-700'}`}>
              {data.governance?.final_check?.is_compliant !== false ? '전 항목 충족' : '위반'}
            </strong>
          </div>
        </div>
      </div>

      {/* 중단 2단 그리드: 도넛+미니테이블 & 위험-수익 산점도 */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* 좌측: 대자산군 배분 도넛 + 3열 미니 테이블 */}
        <div className="lg:col-span-5 bg-white border border-slate-200 rounded-lg p-5 flex flex-col justify-between">
          <div>
            <div className="border-b border-slate-100 pb-3 mb-3">
              <h3 className="text-sm font-bold text-[#0F172A]">대자산군별 배분 비중 (Asset Allocation)</h3>
              <p className="text-xs text-slate-500 mt-0.5">
                {data.macro_step.regime.split(' (')[0]} 국면 대응 · 목표 비중 vs {bmShort}
              </p>
            </div>

            <div className="h-48 relative">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={categoryRows}
                    cx="50%"
                    cy="50%"
                    innerRadius={56}
                    outerRadius={80}
                    paddingAngle={2}
                    dataKey="value"
                    isAnimationActive={false}
                  >
                    {categoryRows.map((entry, idx) => (
                      <Cell key={`cell-${idx}`} fill={entry.color} stroke="#FFFFFF" strokeWidth={2} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={LIGHT_TOOLTIP} formatter={(value) => `${Number(value).toFixed(2)}%`} />
                </PieChart>
              </ResponsiveContainer>
              {/* 도넛 중앙 요약 지표 */}
              <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                <span className="text-[10px] font-medium text-slate-500">위험자산 합계</span>
                <span className="text-lg font-bold text-[#0F172A] tabular-nums">{riskyWeight.toFixed(1)}%</span>
                <span className="text-[10px] text-slate-400 tabular-nums">안전 {(100 - riskyWeight).toFixed(1)}%</span>
              </div>
            </div>
          </div>

          {/* 3열 미니 테이블 (중복 진행바 제거) */}
          <div className="mt-3 pt-3 border-t border-slate-100">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-[11px] text-slate-500 border-b border-slate-100">
                  <th className="pb-1.5 text-left font-medium">자산군</th>
                  <th className="pb-1.5 text-right font-medium">목표 비중</th>
                  <th className="pb-1.5 text-right font-medium">{bmShort}</th>
                  <th className="pb-1.5 text-right font-medium">틸트</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 tabular-nums">
                {categoryRows.map((row) => {
                  const tilt = row.value - row.bench;
                  return (
                    <tr key={row.key}>
                      <td className="py-1.5 text-left">
                        <span className="inline-flex items-center gap-1.5 text-slate-700 font-medium">
                          <span className="h-2.5 w-2.5 rounded-sm flex-shrink-0" style={{ backgroundColor: row.color }} />
                          <span>{row.key}</span>
                        </span>
                      </td>
                      <td className="py-1.5 text-right font-mono font-bold text-[#0F172A]">{row.value.toFixed(2)}%</td>
                      <td className="py-1.5 text-right font-mono text-slate-500">{row.bench.toFixed(1)}%</td>
                      <td
                        className={`py-1.5 text-right font-mono font-semibold ${
                          tilt > 0.05 ? 'text-emerald-700' : tilt < -0.05 ? 'text-rose-700' : 'text-slate-400'
                        }`}
                      >
                        {tilt > 0 ? `+${tilt.toFixed(1)}%p` : `${tilt.toFixed(1)}%p`}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* 우측: 위험-수익 산점도 (Risk-Return Scatter Plot) */}
        <div className="lg:col-span-7 bg-white border border-slate-200 rounded-lg p-5 flex flex-col justify-between">
          <div>
            <div className="border-b border-slate-100 pb-3 mb-3 flex items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-bold text-[#0F172A]">
                  위험-수익 포지셔닝 (Risk-Return Scatter Plot)
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  X축 사전 변동성(%) · Y축 예상 명목수익률(%) · 음영 영역은 IPS 허용 변동성 밴드
                </p>
              </div>
              <span className="text-[11px] px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-medium border border-blue-200 whitespace-nowrap">
                IPS [{data.ips.volatility_min}~{data.ips.volatility_max}%]
              </span>
            </div>

            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart margin={{ top: 12, right: 16, left: -10, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis
                    type="number"
                    dataKey="vol"
                    name="연 변동성"
                    unit="%"
                    domain={[minVolX, maxVolX]}
                    stroke="#64748B"
                    fontSize={11}
                    tickLine={false}
                  />
                  <YAxis
                    type="number"
                    dataKey="ret"
                    name="기대수익률"
                    unit="%"
                    domain={[minRetY, maxRetY]}
                    stroke="#64748B"
                    fontSize={11}
                    tickLine={false}
                  />
                  <ZAxis type="number" dataKey="z" range={[60, 220]} />
                  <ReferenceArea
                    x1={data.ips.volatility_min}
                    x2={data.ips.volatility_max}
                    fill="#EFF6FF"
                    fillOpacity={0.75}
                    stroke="#BFDBFE"
                    strokeDasharray="3 3"
                  />
                  <Tooltip
                    contentStyle={LIGHT_TOOLTIP}
                    cursor={{ strokeDasharray: '3 3' }}
                    content={({ active, payload }) => {
                      if (!active || !payload?.length) return null;
                      const pt = payload[0].payload as { name: string; vol: number; ret: number; sharpe: number };
                      return (
                        <div className="bg-white border border-slate-200 rounded-md shadow-md p-2.5 text-xs tabular-nums">
                          <div className="font-bold text-[#0F172A] mb-1">{pt.name}</div>
                          <div className="text-slate-600">기대수익률: <strong className="text-[#0F172A]">{pt.ret.toFixed(2)}%</strong></div>
                          <div className="text-slate-600">사전 변동성: <strong className="text-[#0F172A]">{pt.vol.toFixed(2)}%</strong></div>
                          <div className="text-slate-600">샤프 지수: <strong className="text-blue-700">{pt.sharpe.toFixed(3)}</strong></div>
                        </div>
                      );
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Scatter name="개별 최적화 모델" data={candidatePoints} fill="#64748B" fillOpacity={0.7} isAnimationActive={false} />
                  <Scatter name={bmShort} data={benchmarkPoint} fill="#D97706" isAnimationActive={false} />
                  <Scatter name="최종 SAA (CIO 앙상블)" data={finalPoint} fill="#051C2C" isAnimationActive={false} />
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="mt-3 p-3 rounded-md bg-slate-50 border border-slate-200 flex items-start gap-2 text-xs text-slate-700">
            <CheckCircle2 className="h-4 w-4 text-emerald-600 flex-shrink-0 mt-0.5" />
            <p className="leading-relaxed">
              <strong>효율성 진단:</strong> 최종 SAA는 IPS 변동성 밴드(파란 음영) 내에서 {bmShort} 대비 변동성을{' '}
              <strong className="text-[#0F172A] tabular-nums">{comp.bench_volatility_pct}% → {fp.volatility_pct}%</strong>로 낮추면서도 샤프 지수{' '}
              <strong className="text-blue-700 tabular-nums">{fp.sharpe_ratio.toFixed(3)}</strong>을 달성했습니다.
            </p>
          </div>
        </div>
      </div>

      {/* 하단 자산군별 최종 권고 비중 및 리스크 기여도 표 */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-[#0F172A]">
              {fp.asset_breakdown.length}개 자산군별 최종 권고 비중 및 리스크 기여도 ({isNps ? '국내자산 + 글로벌 ETF' : 'Exhibit 11'})
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              각 유동성 ETF의 목표 비중, 포트폴리오 전체 변동성에 대한 한계 위험 기여도(RC) 및 {bmShort} 대비 액티브 틸트
            </p>
          </div>
          <span className="text-[11px] font-mono text-slate-500 whitespace-nowrap">{fp.asset_breakdown.length} ETFs</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
              <tr>
                <th className="py-2.5 px-4">자산군 명칭</th>
                <th className="py-2.5 px-3">티커</th>
                <th className="py-2.5 px-3">통화</th>
                <th className="py-2.5 px-3">대분류</th>
                <th className="py-2.5 px-3 text-right">목표 비중</th>
                <th className="py-2.5 px-3 text-right">위험 기여도 (RC)</th>
                <th className="py-2.5 px-3 text-right">{bmShort}</th>
                <th className="py-2.5 px-4 text-right">액티브 틸트</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {fp.asset_breakdown.map((asset) => {
                const tilt = asset.weight_pct - asset.bench_weight_pct;
                const isKrw = asset.currency === 'KRW';
                const badgeColor =
                  asset.category === '주식'
                    ? 'bg-blue-50 text-blue-700 border-blue-200'
                    : asset.category === '채권'
                      ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                      : asset.category === '실물자산'
                        ? 'bg-amber-50 text-amber-700 border-amber-200'
                        : 'bg-slate-100 text-slate-600 border-slate-200';
                return (
                  <tr key={asset.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-2.5 px-4 font-medium text-[#0F172A]">{asset.name}</td>
                    <td className="py-2.5 px-3 font-mono font-semibold text-blue-700">{asset.ticker}</td>
                    <td className="py-2.5 px-3">
                      <span
                        className={`px-1.5 py-0.5 rounded font-mono text-[10px] font-bold border ${
                          isKrw
                            ? 'bg-indigo-50 text-indigo-700 border-indigo-200'
                            : 'bg-slate-50 text-slate-600 border-slate-200'
                        }`}
                      >
                        {asset.currency || 'USD'}
                      </span>
                    </td>
                    <td className="py-2.5 px-3">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-medium border ${badgeColor}`}>
                        {asset.category}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono font-bold text-[#0F172A] tabular-nums">
                      {asset.weight_pct.toFixed(2)}%
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono text-slate-600 tabular-nums">
                      {asset.risk_contrib_pct.toFixed(2)}%
                    </td>
                    <td className="py-2.5 px-3 text-right font-mono text-slate-500 tabular-nums">
                      {asset.bench_weight_pct.toFixed(1)}%
                    </td>
                    <td className="py-2.5 px-4 text-right font-mono font-semibold tabular-nums">
                      <span className={tilt > 0.05 ? 'text-emerald-700' : tilt < -0.05 ? 'text-rose-700' : 'text-slate-400'}>
                        {tilt > 0 ? `+${tilt.toFixed(2)}%p` : `${tilt.toFixed(2)}%p`}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* P3: Meta-Agent 사후 학습 보정 로그 및 실행 이력 (Run History) */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <button
          type="button"
          onClick={() => setMetaOpen((v) => !v)}
          className="w-full px-5 py-3.5 flex items-center justify-between text-left hover:bg-slate-50 transition"
        >
          <div className="flex items-center gap-2">
            <History className="h-4 w-4 text-blue-700" />
            <div>
              <h3 className="text-sm font-bold text-[#0F172A]">
                Meta-Agent 사후 보정 로그 & 실행 이력 (Run History · {runHistory.length}건)
              </h3>
              <p className="text-[11px] text-slate-500">
                과거 {sampleMonths}개월 실현수익률 vs 현재 CMA 기대수익률 편차 분석 및 시나리오·IPS 변경 실행 감사 로그
              </p>
            </div>
          </div>
          {metaOpen ? <ChevronUp className="h-4 w-4 text-slate-400" /> : <ChevronDown className="h-4 w-4 text-slate-400" />}
        </button>

        {metaOpen && (
          <div className="border-t border-slate-200 p-5 space-y-5">
            {data.meta_calibration && data.meta_calibration.length > 0 && (
              <div>
                <h4 className="text-xs font-bold text-slate-800 mb-2">
                  과거 {sampleMonths}개월 실현 연평균 수익률 vs 현재 10년 CMA 예측 보정 편차 (상위 8개 자산)
                </h4>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                      <tr>
                        <th className="py-2 px-3">자산군</th>
                        <th className="py-2 px-2.5 text-right">과거 {sampleMonths}개월 실현</th>
                        <th className="py-2 px-2.5 text-right">현재 CMA 전망</th>
                        <th className="py-2 px-2.5 text-right">보정 편차</th>
                        <th className="py-2 px-3">Meta-Agent 해석</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 tabular-nums">
                      {data.meta_calibration.map((c) => (
                        <tr key={c.asset_id} className="hover:bg-slate-50">
                          <td className="py-2 px-3 font-medium text-slate-900">
                            {c.name} <span className="font-mono text-[10px] text-slate-400">({c.ticker})</span>
                          </td>
                          <td className="py-2 px-2.5 text-right font-mono text-slate-600">{c.realized_13y_pct.toFixed(2)}%</td>
                          <td className="py-2 px-2.5 text-right font-mono font-semibold text-blue-700">{c.cma_forecast_pct.toFixed(2)}%</td>
                          <td
                            className={`py-2 px-2.5 text-right font-mono font-bold ${
                              c.calibration_gap_pct < 0 ? 'text-rose-700' : 'text-emerald-700'
                            }`}
                          >
                            {c.calibration_gap_pct > 0 ? `+${c.calibration_gap_pct.toFixed(2)}%p` : `${c.calibration_gap_pct.toFixed(2)}%p`}
                          </td>
                          <td className="py-2 px-3 text-[11px] text-slate-600">{c.note}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {runHistory.length > 0 && (
              <div>
                <h4 className="text-xs font-bold text-slate-800 mb-2">파이프라인 실행 이력 (최근 {runHistory.length}회)</h4>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                      <tr>
                        <th className="py-2 px-2.5 text-center">#</th>
                        <th className="py-2 px-2.5">실행 시각</th>
                        <th className="py-2 px-2.5">모드</th>
                        <th className="py-2 px-2.5">거시 시나리오</th>
                        <th className="py-2 px-2.5 text-right">환헤지</th>
                        <th className="py-2 px-2.5 text-right">기대수익</th>
                        <th className="py-2 px-2.5 text-right">변동성</th>
                        <th className="py-2 px-2.5 text-right">샤프</th>
                        <th className="py-2 px-2.5 text-right">주식비중</th>
                        <th className="py-2 px-2.5 text-center">적격</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 tabular-nums">
                      {runHistory.slice(0, 10).map((h) => (
                        <tr key={h.run_id} className="hover:bg-slate-50">
                          <td className="py-1.5 px-2.5 text-center font-mono text-slate-400">{h.run_id}</td>
                          <td className="py-1.5 px-2.5 font-mono text-[11px] text-slate-600">{h.timestamp}</td>
                          <td className="py-1.5 px-2.5 font-semibold text-slate-800 uppercase">{h.mode}</td>
                          <td className="py-1.5 px-2.5 text-slate-700">{h.regime}</td>
                          <td className="py-1.5 px-2.5 text-right font-mono text-slate-600">
                            {h.mode === 'nps' ? `${h.fx_hedge_ratio}%` : '-'}
                          </td>
                          <td className="py-1.5 px-2.5 text-right font-mono font-semibold text-slate-900">{h.expected_return_pct.toFixed(2)}%</td>
                          <td className="py-1.5 px-2.5 text-right font-mono text-slate-600">{h.volatility_pct.toFixed(2)}%</td>
                          <td className="py-1.5 px-2.5 text-right font-mono font-bold text-blue-700">{h.sharpe_ratio.toFixed(3)}</td>
                          <td className="py-1.5 px-2.5 text-right font-mono text-slate-700">{h.equity_pct.toFixed(1)}%</td>
                          <td className="py-1.5 px-2.5 text-center font-mono text-emerald-700 font-semibold">{h.eligible_str}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
