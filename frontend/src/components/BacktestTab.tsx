import React, { useEffect, useMemo, useState } from 'react';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
} from 'recharts';
import { AlertCircle, RefreshCw, Database, Download, CheckCircle2, ExternalLink } from 'lucide-react';
import type { PipelineResult, BacktestResult, BacktestRow } from '../types';

interface BacktestTabProps {
  data: PipelineResult;
}

const COLORS = { final: '#051C2C', benchmark: '#94A3B8', overlay: '#D97706' };
const LIGHT_TOOLTIP = {
  backgroundColor: '#FFFFFF',
  borderColor: '#CBD5E1',
  borderRadius: '6px',
  fontSize: '12px',
  color: '#0F172A',
  boxShadow: '0 4px 12px rgba(15, 23, 42, 0.08)',
};

const fmtPct = (v: number) => `${v > 0 ? '+' : ''}${v.toFixed(2)}%`;

const heatColor = (v: number) => {
  const a = Math.min(Math.abs(v) / 30, 1) * 0.25 + 0.06;
  return v >= 0 ? `rgba(5, 150, 105, ${a})` : `rgba(220, 38, 38, ${a})`;
};

export const BacktestTab: React.FC<BacktestTabProps> = ({ data }) => {
  const [bt, setBt] = useState<BacktestResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [overlay, setOverlay] = useState<string | null>(null);
  const [costBps, setCostBps] = useState<number>(10);
  const [fxHedge, setFxHedge] = useState<number>(50);

  const mode = data.mode || data.ips.mode || 'nps';

  useEffect(() => {
    let cancelled = false;
    setError(null);
    fetch(`/api/backtest?mode=${mode}&cost_bps=${costBps}&fx_hedge=${fxHedge}`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((json: BacktestResult) => {
        if (!cancelled) setBt(json);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [data, mode, costBps, fxHedge]);

  const navData = useMemo(() => {
    if (!bt) return [];
    return bt.dates.map((date, i) => ({
      date,
      final: bt.series.final[i],
      benchmark: bt.series.benchmark[i],
      ...(overlay ? { overlay: bt.series[overlay][i] } : {}),
    }));
  }, [bt, overlay]);

  const drawdownData = useMemo(() => {
    if (!bt) return [];
    let peakF = 0;
    let peakB = 0;
    return bt.dates.map((date, i) => {
      peakF = Math.max(peakF, bt.series.final[i]);
      peakB = Math.max(peakB, bt.series.benchmark[i]);
      return {
        date,
        final: Math.round((bt.series.final[i] / peakF - 1) * 10000) / 100,
        benchmark: Math.round((bt.series.benchmark[i] / peakB - 1) * 10000) / 100,
      };
    });
  }, [bt]);

  if (error) {
    return (
      <div className="p-4 rounded-lg bg-amber-50 border border-amber-200 flex items-center gap-2 text-xs text-amber-900">
        <AlertCircle className="h-4 w-4 text-amber-600" />
        <span>백테스트를 불러오지 못했습니다: {error}</span>
      </div>
    );
  }

  if (!bt) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-500 gap-2 text-xs">
        <RefreshCw className="h-4 w-4 animate-spin text-[#051C2C]" />
        <span>18개 ETF 실제 월간 총수익률 백테스트 계산 중...</span>
      </div>
    );
  }

  const byKey = Object.fromEntries(bt.rows.map((r) => [r.key, r])) as Record<string, BacktestRow>;
  const final = byKey.final;
  const bench = byKey.benchmark;
  const overlayRow = overlay ? byKey[overlay] : null;

  const annualData = bt.annual.years.map((year, i) => ({
    year: bt.annual.months[i] < 12 ? `${year}*` : year,
    final: bt.annual.final[i],
    benchmark: bt.annual.benchmark[i],
  }));
  const partialNote = bt.annual.years
    .map((y, i) => (bt.annual.months[i] < 12 ? `${y}년은 ${bt.annual.months[i]}개월` : null))
    .filter(Boolean)
    .join(', ');

  const kpis = [
    {
      label: '순 연평균 수익률 (Net CAGR)',
      f: fmtPct(final.cagr_pct),
      sub: `세전(Gross) ${fmtPct(final.gross_cagr_pct ?? final.cagr_pct)} · 60/40 ${fmtPct(bench.cagr_pct)}`,
    },
    {
      label: '실현 연 변동성',
      f: `${final.volatility_pct.toFixed(2)}%`,
      sub: `60/40 벤치마크: ${bench.volatility_pct.toFixed(2)}%`,
    },
    {
      label: `실현 샤프 비율 (Rf ${bt.risk_free_pct}%)`,
      f: final.sharpe_ratio.toFixed(3),
      sub: `60/40 벤치마크: ${bench.sharpe_ratio.toFixed(3)}`,
    },
    {
      label: '실현 최대 낙폭 (MDD)',
      f: `${final.max_drawdown_pct.toFixed(2)}%`,
      sub: `연 회전율 ${(final.annual_turnover_pct ?? 0).toFixed(1)}% · 60/40 ${bench.max_drawdown_pct.toFixed(2)}%`,
    },
  ];

  return (
    <div className="space-y-6">
      {/* 상단 실무 파라미터 컨트롤 바 & 데이터 원천 */}
      <div className="bg-white border border-slate-200 rounded-lg p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="flex items-start gap-2.5">
          <Database className="h-4 w-4 text-emerald-600 mt-0.5 flex-shrink-0" />
          <div className="text-xs">
            <div className="font-bold text-slate-900 flex items-center gap-2 flex-wrap">
              <span>실데이터 백테스트 ({bt.period.start} ~ {bt.period.end} · {bt.period.months}개월)</span>
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-semibold">
                <CheckCircle2 className="h-3 w-3" />
                {bt.data.source} · 결측 {bt.data.missing_values}건
              </span>
            </div>
            <p className="text-slate-500 mt-0.5">{bt.rebalance}</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          <label className="flex items-center gap-1.5 text-slate-600">
            <span className="font-medium">거래비용</span>
            <select
              value={costBps}
              onChange={(e) => setCostBps(Number(e.target.value))}
              className="bg-white border border-slate-300 rounded-md px-2.5 py-1.5 text-slate-900 font-medium focus:border-blue-600 focus:outline-none"
            >
              <option value={0}>0 bps (미반영)</option>
              <option value={10}>10 bps (기관 표준)</option>
              <option value={20}>20 bps (보수적)</option>
            </select>
          </label>

          <label className="flex items-center gap-1.5 text-slate-600">
            <span className="font-medium">원/달러 환헤지</span>
            <select
              value={fxHedge}
              onChange={(e) => setFxHedge(Number(e.target.value))}
              className="bg-white border border-slate-300 rounded-md px-2.5 py-1.5 text-slate-900 font-medium focus:border-blue-600 focus:outline-none"
            >
              <option value={0}>0% (환오픈)</option>
              <option value={50}>50% (부분 헤지)</option>
              <option value={100}>100% (완전 헤지)</option>
            </select>
          </label>

          <a
            href={`/api/backtest/data.csv?mode=${mode}`}
            download
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-slate-100 hover:bg-slate-200 border border-slate-300 text-slate-800 font-medium transition"
          >
            <Download className="h-3.5 w-3.5" />
            <span>원본 CSV</span>
          </a>
        </div>
      </div>

      {/* KPI 4단 스트립 */}
      <div className="bg-white border border-slate-200 rounded-lg grid grid-cols-2 lg:grid-cols-4 divide-y lg:divide-y-0 lg:divide-x divide-slate-200">
        {kpis.map((k) => (
          <div key={k.label} className="p-4">
            <div className="text-[11px] font-medium text-slate-500">{k.label}</div>
            <div className="text-2xl font-bold text-slate-900 tabular-nums mt-1">{k.f}</div>
            <div className="text-[11px] text-slate-500 mt-1 tabular-nums">{k.sub}</div>
          </div>
        ))}
      </div>

      {/* 누적 성과 차트 */}
      <div className="bg-white border border-slate-200 rounded-lg p-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
          <h4 className="text-sm font-bold text-slate-900">누적 성과 추이 (시작 = 100, 거래비용·환헤지 반영)</h4>
          <span className="text-[11px] text-slate-500">
            {overlayRow ? `비교 중: ${overlayRow.name} · ` : ''}아래 포트폴리오 표에서 행을 클릭하면 곡선을 겹쳐 비교할 수 있습니다
          </span>
        </div>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={navData} margin={{ top: 5, right: 12, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
              <XAxis dataKey="date" stroke="#64748B" fontSize={11} minTickGap={40} tickLine={false} />
              <YAxis stroke="#64748B" fontSize={11} domain={['auto', 'auto']} tickLine={false} />
              <Tooltip contentStyle={LIGHT_TOOLTIP} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line type="monotone" dataKey="final" name="최종 SAA" stroke={COLORS.final} strokeWidth={2.5} dot={false} isAnimationActive={false} />
              <Line type="monotone" dataKey="benchmark" name="60/40 벤치마크" stroke={COLORS.benchmark} strokeWidth={1.75} dot={false} isAnimationActive={false} />
              {overlayRow && (
                <Line type="monotone" dataKey="overlay" name={overlayRow.name} stroke={COLORS.overlay} strokeWidth={1.75} dot={false} isAnimationActive={false} />
              )}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 낙폭 · 연도별 수익률 2단 차트 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <h4 className="text-sm font-bold text-slate-900">고점 대비 낙폭 (Underwater Drawdown, %)</h4>
          <p className="text-[11px] text-slate-500 mt-0.5 mb-3 tabular-nums">
            최대 낙폭: 최종 SAA {final.max_drawdown_pct.toFixed(2)}% · 60/40 {bench.max_drawdown_pct.toFixed(2)}%
          </p>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={drawdownData} margin={{ top: 5, right: 10, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="date" stroke="#64748B" fontSize={11} minTickGap={50} tickLine={false} />
                <YAxis stroke="#64748B" fontSize={11} tickLine={false} />
                <Tooltip contentStyle={LIGHT_TOOLTIP} formatter={(v) => `${v}%`} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area type="monotone" dataKey="benchmark" name="60/40 벤치마크" stroke={COLORS.benchmark} fill={COLORS.benchmark} fillOpacity={0.18} isAnimationActive={false} />
                <Area type="monotone" dataKey="final" name="최종 SAA" stroke={COLORS.final} fill="#1D4ED8" fillOpacity={0.16} isAnimationActive={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <h4 className="text-sm font-bold text-slate-900">연도별 실현 수익률 (%)</h4>
          <p className="text-[11px] text-slate-500 mt-0.5 mb-3">{partialNote ? `* ${partialNote}` : '달력 연도 기준'}</p>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={annualData} margin={{ top: 5, right: 10, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="year" stroke="#64748B" fontSize={11} tickLine={false} />
                <YAxis stroke="#64748B" fontSize={11} tickLine={false} />
                <Tooltip contentStyle={LIGHT_TOOLTIP} formatter={(v) => `${v}%`} cursor={{ fill: '#F1F5F9' }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <ReferenceLine y={0} stroke="#94A3B8" />
                <Bar dataKey="final" name="최종 SAA" fill={COLORS.final} radius={[3, 3, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="benchmark" name="60/40 벤치마크" fill={COLORS.benchmark} radius={[3, 3, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* 23개 포트폴리오 성과 비교 표 */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h4 className="text-sm font-bold text-slate-900">
            포트폴리오별 실현 성과 (거래비용 {costBps}bps · 환헤지 {fxHedge}% 반영 Net 기준, 샤프 순)
          </h4>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200 font-semibold">
              <tr>
                <th className="py-2.5 px-3 text-center">순위</th>
                <th className="py-2.5 px-3">포트폴리오</th>
                <th className="py-2.5 px-3">분류</th>
                <th className="py-2.5 px-3 text-right">순 연수익(Net)</th>
                <th className="py-2.5 px-3 text-right">연 회전율</th>
                <th className="py-2.5 px-3 text-right">연 변동성</th>
                <th className="py-2.5 px-3 text-right">샤프</th>
                <th className="py-2.5 px-3 text-right">최대 낙폭</th>
                <th className="py-2.5 px-4 text-right">최종 NAV</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {bt.rows.map((r, i) => {
                const fixed = r.is_final || r.is_benchmark;
                const selected = r.key === overlay;
                const rowClass = r.is_final
                  ? 'bg-blue-50/70'
                  : r.is_benchmark
                    ? 'bg-slate-100/70'
                    : selected
                      ? 'bg-amber-50 cursor-pointer'
                      : 'hover:bg-slate-50 cursor-pointer';
                return (
                  <tr
                    key={r.key}
                    className={rowClass}
                    onClick={() => !fixed && setOverlay(selected ? null : r.key)}
                  >
                    <td className="py-2 px-3 text-center font-mono text-slate-500 tabular-nums">{i + 1}</td>
                    <td className={`py-2 px-3 font-semibold ${r.is_final ? 'text-blue-800' : 'text-slate-900'}`}>
                      {r.name}
                    </td>
                    <td className="py-2 px-3 text-slate-500">{r.category}</td>
                    <td className="py-2 px-3 text-right font-mono font-semibold text-slate-900 tabular-nums">
                      {fmtPct(r.cagr_pct)}
                    </td>
                    <td className="py-2 px-3 text-right font-mono text-slate-600 tabular-nums">
                      {(r.annual_turnover_pct ?? 0).toFixed(1)}%
                    </td>
                    <td className="py-2 px-3 text-right font-mono text-slate-600 tabular-nums">
                      {r.volatility_pct.toFixed(2)}%
                    </td>
                    <td className="py-2 px-3 text-right font-mono font-bold text-blue-700 tabular-nums">
                      {r.sharpe_ratio.toFixed(2)}
                    </td>
                    <td className="py-2 px-3 text-right font-mono text-rose-700 tabular-nums">
                      {r.max_drawdown_pct.toFixed(2)}%
                    </td>
                    <td className="py-2 px-4 text-right font-mono text-slate-700 tabular-nums">
                      {r.final_nav.toFixed(1)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* ETF별 연도 수익률 히트맵 */}
      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h4 className="text-sm font-bold text-slate-900">18개 ETF 연도별 실제 수익률 매트릭스 (%)</h4>
          <p className="text-xs text-slate-500 mt-0.5">
            티커를 클릭하면 Yahoo Finance 공식 과거 시세 페이지로 이동해 원자료 수치를 직접 대조할 수 있습니다.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[11px] font-mono tabular-nums">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="py-2 px-3 font-sans font-semibold sticky left-0 bg-slate-50">ETF</th>
                {bt.annual.years.map((y, i) => (
                  <th key={y} className="py-2 px-2 text-right font-semibold">
                    {bt.annual.months[i] < 12 ? `${y}*` : y}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {bt.assets.map((a) => (
                <tr key={a.ticker} className="hover:bg-slate-50">
                  <td className="py-1.5 px-3 sticky left-0 bg-white border-r border-slate-100">
                    <a
                      href={a.yahoo_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-bold text-blue-700 hover:underline"
                    >
                      <span>{a.ticker}</span>
                      <ExternalLink className="h-2.5 w-2.5" />
                    </a>
                  </td>
                  {bt.annual.by_ticker[a.ticker].map((v, idx) => (
                    <td
                      key={idx}
                      className={`py-1.5 px-2 text-right font-medium ${v >= 0 ? 'text-emerald-900' : 'text-rose-900'}`}
                      style={{ backgroundColor: heatColor(v) }}
                    >
                      {v > 0 ? `+${v.toFixed(1)}` : v.toFixed(1)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
