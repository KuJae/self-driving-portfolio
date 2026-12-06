import React from 'react';
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Legend,
} from 'recharts';
import { CheckCircle2 } from 'lucide-react';
import type { PipelineResult } from '../types';
import { InfoTooltip } from './InfoTooltip';

interface OverviewTabProps {
  data: PipelineResult;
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

export const OverviewTab: React.FC<OverviewTabProps> = ({ data }) => {
  const fp = data.ensemble_step.final_portfolio;
  const exp = fp.category_exposures;
  const comp = fp.benchmark_comparison;

  const categoryPieData = [
    { name: '주식군 (Equity)', key: '주식', value: exp.equity, color: CATEGORY_COLORS['주식'] },
    { name: '채권군 (Fixed Income)', key: '채권', value: exp.fixed_income, color: CATEGORY_COLORS['채권'] },
    { name: '실물자산 (Real Assets)', key: '실물자산', value: exp.real_assets, color: CATEGORY_COLORS['실물자산'] },
    { name: '현금 버퍼 (Cash)', key: '현금', value: exp.cash, color: CATEGORY_COLORS['현금'] },
  ];

  const isNps = (data.mode || data.ips.mode) === 'nps';
  const bmShort = isNps ? '기준 65/35' : '60/40 BM';
  const benchmarkBarData = [
    { name: '기대수익률 (%)', '최종 SAA': fp.expected_return_pct, '벤치마크': comp.bench_return_pct },
    { name: '연 변동성 (%)', '최종 SAA': fp.volatility_pct, '벤치마크': comp.bench_volatility_pct },
    { name: '샤프지수 (×10)', '최종 SAA': Math.round(fp.sharpe_ratio * 100) / 10, '벤치마크': Math.round(comp.bench_sharpe * 100) / 10 },
    { name: '예상 MDD (%)', '최종 SAA': Math.abs(fp.max_drawdown_est_pct), '벤치마크': Math.abs(comp.bench_mdd_est_pct) },
  ];

  const realReturn = fp.expected_return_pct - data.ips.cpi_estimate;
  const targetNominal = data.ips.cpi_estimate + data.ips.target_real_return;

  return (
    <div className="space-y-6">
      {/* 6대 핵심 KPI 스코어보드 스트립 */}
      <div className="bg-white border border-slate-200 rounded-lg grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 divide-y md:divide-y-0 md:divide-x divide-slate-200">
        <div className="p-4">
          <div className="text-[11px] font-medium text-slate-500">예상 명목수익률</div>
          <div className="text-2xl font-bold text-slate-900 tabular-nums mt-1">{fp.expected_return_pct}%</div>
          <div className={`text-[11px] mt-1 tabular-nums ${fp.expected_return_pct >= targetNominal ? 'text-emerald-700 font-medium' : 'text-slate-500'}`}>
            실질 +{realReturn.toFixed(2)}% (목표 {targetNominal.toFixed(1)}%)
          </div>
        </div>

        <div className="p-4">
          <div className="text-[11px] font-medium text-slate-500">사전 연간변동성</div>
          <div className="text-2xl font-bold text-slate-900 tabular-nums mt-1">{fp.volatility_pct}%</div>
          <div className="text-[11px] text-slate-500 mt-1 tabular-nums">
            IPS 밴드 [{data.ips.volatility_min}% ~ {data.ips.volatility_max}%]
          </div>
        </div>

        <div className="p-4">
          <div className="text-[11px] font-medium text-slate-500">샤프 지수 (Sharpe)</div>
          <div className="text-2xl font-bold text-blue-700 tabular-nums mt-1">{fp.sharpe_ratio}</div>
          <div className="text-[11px] text-emerald-700 font-medium mt-1 tabular-nums">
            {bmShort} ({comp.bench_sharpe}) 대비 우위
          </div>
        </div>

        <div className="p-4">
          <div className="text-[11px] font-medium text-slate-500 inline-flex items-center">
            <span>예상 최대낙폭(MDD)</span>
            <InfoTooltip text="사전 변동성(σ)을 기반으로 추정한 위기 시 전고점 대비 최대 손실 폭입니다. IPS 한도는 -25% 이내입니다." />
          </div>
          <div className="text-2xl font-bold text-rose-700 tabular-nums mt-1">{fp.max_drawdown_est_pct}%</div>
          <div className="text-[11px] text-emerald-700 font-medium mt-1 tabular-nums">
            {bmShort} ({comp.bench_mdd_est_pct}%) 대비 방어
          </div>
        </div>

        <div className="p-4">
          <div className="text-[11px] font-medium text-slate-500 inline-flex items-center">
            <span>트래킹 에러 (TE)</span>
            <InfoTooltip text="전통 60/40 벤치마크 대비 포트폴리오 수익률이 벗어나는 상대적 이탈 위험(표준편차)입니다." />
          </div>
          <div className="text-2xl font-bold text-slate-900 tabular-nums mt-1">{fp.tracking_error_pct}%</div>
          <div className="text-[11px] text-slate-500 mt-1 tabular-nums">
            IPS 한도 &lt; {data.ips.tracking_error_limit}%
          </div>
        </div>

        <div className="p-4">
          <div className="text-[11px] font-medium text-slate-500 inline-flex items-center">
            <span>유효 자산수 (Meucci N)</span>
            <InfoTooltip text="정보 엔트로피 기반 실질 분산 자산 개수입니다. 숫자가 클수록 특정 ETF 쏠림 없이 고르게 분산됨을 뜻합니다." />
          </div>
          <div className="text-2xl font-bold text-slate-900 tabular-nums mt-1">{fp.effective_n}개</div>
          <div className="text-[11px] text-slate-500 mt-1">{fp.asset_breakdown.length}개 ETF 유니버스</div>
        </div>
      </div>

      {/* 중단 2단 그리드: 대자산군 배분 & 60/40 벤치마크 비교 */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 bg-white border border-slate-200 rounded-lg p-5">
          <div className="border-b border-slate-100 pb-3 mb-4">
            <h3 className="text-sm font-bold text-slate-900">대자산군별 배분 비중 (Asset Allocation)</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              거시 국면({data.macro_step.regime.split(' (')[0]})을 반영한 4대 자산군 목표 배분
            </p>
          </div>

          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categoryPieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={56}
                  outerRadius={82}
                  paddingAngle={2}
                  dataKey="value"
                  isAnimationActive={false}
                >
                  {categoryPieData.map((entry, idx) => (
                    <Cell key={`cell-${idx}`} fill={entry.color} stroke="#FFFFFF" strokeWidth={2} />
                  ))}
                </Pie>
                <Tooltip contentStyle={LIGHT_TOOLTIP} formatter={(value) => `${value}%`} />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-3 space-y-2.5 pt-3 border-t border-slate-100">
            {categoryPieData.map((item) => (
              <div key={item.name} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: item.color }} />
                    <span className="text-slate-700 font-medium">{item.name}</span>
                  </div>
                  <span className="font-mono font-bold text-slate-900 tabular-nums">{item.value.toFixed(2)}%</span>
                </div>
                <div className="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full"
                    style={{ width: `${Math.min(100, item.value)}%`, backgroundColor: item.color }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-7 bg-white border border-slate-200 rounded-lg p-5 flex flex-col justify-between">
          <div>
            <div className="border-b border-slate-100 pb-3 mb-4 flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-slate-900">최종 SAA 포트폴리오 vs {comp.benchmark_name}</h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  기대수익률, 사전 변동성, 샤프지수 및 예상 최대낙폭(절대값) 비교
                </p>
              </div>
              <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-600 font-medium border border-slate-200">
                Ex-ante 비교
              </span>
            </div>

            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={benchmarkBarData} margin={{ top: 10, right: 16, left: -10, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                  <XAxis dataKey="name" stroke="#64748B" fontSize={11} tickLine={false} />
                  <YAxis stroke="#64748B" fontSize={11} tickLine={false} />
                  <Tooltip contentStyle={LIGHT_TOOLTIP} cursor={{ fill: '#F1F5F9' }} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="최종 SAA" fill="#051C2C" radius={[4, 4, 0, 0]} maxBarSize={36} isAnimationActive={false} />
                  <Bar dataKey="벤치마크" name={bmShort} fill="#94A3B8" radius={[4, 4, 0, 0]} maxBarSize={36} isAnimationActive={false} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="mt-4 p-3 rounded-md bg-slate-50 border border-slate-200 flex items-start gap-2 text-xs text-slate-700">
            <CheckCircle2 className="h-4 w-4 text-emerald-600 flex-shrink-0 mt-0.5" />
            <p className="leading-relaxed">
              <strong>거버넌스 진단:</strong> {comp.benchmark_name} 대비 사전 트래킹 에러는{' '}
              <strong className="text-slate-900 tabular-nums">{fp.tracking_error_pct}%</strong>(한도 {data.ips.tracking_error_limit}%) 이내로 통제되며, 예상 최대낙폭(MDD)을{' '}
              <strong className="text-slate-900 tabular-nums">{comp.bench_mdd_est_pct}% → {fp.max_drawdown_est_pct}%</strong>로 방어합니다.
            </p>
          </div>
        </div>
      </div>

      {/* 하단 자산군별 최종 권고 비중 및 리스크 기여도 표 */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-900">
              {fp.asset_breakdown.length}개 자산군별 최종 권고 비중 및 리스크 기여도 ({isNps ? '국내자산 + 글로벌 ETF' : 'Exhibit 11'})
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              각 유동성 ETF의 목표 비중, 포트폴리오 전체 변동성에 대한 한계 위험 기여도(RC) 및 {bmShort} 대비 액티브 틸트
            </p>
          </div>
          <span className="text-[11px] font-mono text-slate-500">{fp.asset_breakdown.length} ETFs</span>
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
                    <td className="py-2.5 px-4 font-medium text-slate-900">{asset.name}</td>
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
                    <td className="py-2.5 px-3 text-right font-mono font-bold text-slate-900 tabular-nums">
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
    </div>
  );
};
