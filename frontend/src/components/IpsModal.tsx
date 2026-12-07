import React, { useState, useEffect } from 'react';
import { X, SlidersHorizontal, CheckCircle2 } from 'lucide-react';
import type { IPSConfig } from '../types';

interface IpsModalProps {
  isOpen: boolean;
  onClose: () => void;
  ips: IPSConfig;
  onSaveAndRun: (newIps: IPSConfig) => void;
}

const AUTONOMY_OPTIONS = [
  { prefix: 'L2', value: 'L2 (증강 통제 - 각 단계별 인간 승인)', label: 'L2 (증강 통제 - 각 단계별 인간 승인)' },
  { prefix: 'L3', value: 'L3 (조건부 자율화 - 위원회 최종 승인)', label: 'L3 (조건부 자율화 - 위원회 최종 승인, 표준)' },
  { prefix: 'L4', value: 'L4 (고도 자율화 - IPS 경계 내 자율 리밸런싱)', label: 'L4 (고도 자율화 - IPS 경계 내 자율 리밸런싱)' },
  { prefix: 'L5', value: 'L5 (완전 자율화 - 메타 에이전트 자율 진화)', label: 'L5 (완전 자율화 - 메타 에이전트 자율 진화)' },
];

const normalizeAutonomyLevel = (raw: string): string => {
  const prefix = (raw || 'L3').trim().slice(0, 2).toUpperCase();
  const matched = AUTONOMY_OPTIONS.find((opt) => opt.prefix === prefix);
  return matched ? matched.value : AUTONOMY_OPTIONS[1].value;
};

export const IpsModal: React.FC<IpsModalProps> = ({
  isOpen,
  onClose,
  ips,
  onSaveAndRun,
}) => {
  const [form, setForm] = useState<IPSConfig>({
    ...ips,
    autonomy_level: normalizeAutonomyLevel(ips.autonomy_level),
  });

  useEffect(() => {
    setForm({
      ...ips,
      bond_min: ips.bond_min ?? 20,
      bond_max: ips.bond_max ?? 60,
      alt_min: ips.alt_min ?? 0,
      alt_max: ips.alt_max ?? 25,
      domestic_equity_max: ips.domestic_equity_max ?? 25,
      fx_hedge_ratio: ips.fx_hedge_ratio ?? 50,
      autonomy_level: normalizeAutonomyLevel(ips.autonomy_level),
    });
  }, [ips, isOpen]);

  if (!isOpen) return null;

  const isNps = (ips.mode || 'nps') === 'nps';

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSaveAndRun(form);
    onClose();
  };

  const inputCls =
    'w-full bg-white border border-slate-300 rounded-md px-3 py-2 text-slate-900 font-mono tabular-nums text-xs focus:border-blue-600 focus:ring-1 focus:ring-blue-600 focus:outline-none';

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-[1px]">
      <div className="bg-white w-full max-w-md h-full shadow-2xl border-l border-slate-200 flex flex-col">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-4 w-4 text-blue-700" />
            <h3 className="text-sm font-bold text-slate-900">투자원칙보고서(IPS) 제약조건 설정</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded-md text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="flex-1 overflow-y-auto p-5 space-y-4 text-xs">
          <p className="text-slate-600 leading-relaxed bg-slate-50 border border-slate-200 rounded-md p-3">
            인간 투자위원회는 수리 계산 대신 <strong>IPS(투자원칙보고서)</strong>를 통해 자율 에이전트의 위험 예산과 자산군 허용 경계를 설정합니다. 저장 즉시 6단계 파이프라인이 재실행됩니다.
          </p>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-700 font-semibold mb-1">목표 실질수익률 (CPI + %)</label>
              <input
                type="number"
                step="0.1"
                value={form.target_real_return}
                onChange={(e) => setForm({ ...form, target_real_return: parseFloat(e.target.value) || 0 })}
                className={inputCls}
              />
            </div>
            <div>
              <label className="block text-slate-700 font-semibold mb-1">기준 CPI 예상치 (%)</label>
              <input
                type="number"
                step="0.1"
                value={form.cpi_estimate}
                onChange={(e) => setForm({ ...form, cpi_estimate: parseFloat(e.target.value) || 0 })}
                className={inputCls}
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-700 font-semibold mb-1">최소 허용 변동성 (%)</label>
              <input
                type="number"
                step="0.5"
                value={form.volatility_min}
                onChange={(e) => setForm({ ...form, volatility_min: parseFloat(e.target.value) || 0 })}
                className={inputCls}
              />
            </div>
            <div>
              <label className="block text-slate-700 font-semibold mb-1">최대 허용 변동성 (%)</label>
              <input
                type="number"
                step="0.5"
                value={form.volatility_max}
                onChange={(e) => setForm({ ...form, volatility_max: parseFloat(e.target.value) || 0 })}
                className={inputCls}
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-700 font-semibold mb-1">최대 허용 낙폭 MDD (%)</label>
              <input
                type="number"
                step="1"
                value={form.max_drawdown_limit}
                onChange={(e) => setForm({ ...form, max_drawdown_limit: parseFloat(e.target.value) || 0 })}
                className={inputCls}
              />
            </div>
            <div>
              <label className="block text-slate-700 font-semibold mb-1">트래킹 에러 한도 (%)</label>
              <input
                type="number"
                step="0.5"
                value={form.tracking_error_limit}
                onChange={(e) => setForm({ ...form, tracking_error_limit: parseFloat(e.target.value) || 0 })}
                className={inputCls}
              />
            </div>
          </div>

          {/* 기금운용지침 기반 자산군별 허용범위 */}
          <div className="pt-2 border-t border-slate-200 space-y-3">
            <div className="text-[11px] font-bold text-[#051C2C] uppercase tracking-wider">
              기금운용지침 자산군별 허용범위 & 비유동성 제약
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-700 font-semibold mb-1">최소 주식 비중 (%)</label>
                <input
                  type="number"
                  step="1"
                  value={form.equity_min}
                  onChange={(e) => setForm({ ...form, equity_min: parseFloat(e.target.value) || 0 })}
                  className={inputCls}
                />
              </div>
              <div>
                <label className="block text-slate-700 font-semibold mb-1">최대 주식 비중 (%)</label>
                <input
                  type="number"
                  step="1"
                  value={form.equity_max}
                  onChange={(e) => setForm({ ...form, equity_max: parseFloat(e.target.value) || 0 })}
                  className={inputCls}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-700 font-semibold mb-1">최소 채권 비중 (%)</label>
                <input
                  type="number"
                  step="1"
                  value={form.bond_min ?? 20}
                  onChange={(e) => setForm({ ...form, bond_min: parseFloat(e.target.value) || 0 })}
                  className={inputCls}
                />
              </div>
              <div>
                <label className="block text-slate-700 font-semibold mb-1">최대 채권 비중 (%)</label>
                <input
                  type="number"
                  step="1"
                  value={form.bond_max ?? 60}
                  onChange={(e) => setForm({ ...form, bond_max: parseFloat(e.target.value) || 0 })}
                  className={inputCls}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-700 font-semibold mb-1">대체·실물 최소 (%)</label>
                <input
                  type="number"
                  step="1"
                  value={form.alt_min ?? 0}
                  onChange={(e) => setForm({ ...form, alt_min: parseFloat(e.target.value) || 0 })}
                  className={inputCls}
                />
              </div>
              <div>
                <label className="block text-slate-700 font-semibold mb-1">대체·실물 비유동성 상한 (%)</label>
                <input
                  type="number"
                  step="1"
                  value={form.alt_max ?? 25}
                  onChange={(e) => setForm({ ...form, alt_max: parseFloat(e.target.value) || 0 })}
                  className={inputCls}
                />
              </div>
            </div>

            {isNps && (
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-700 font-semibold mb-1">국내주식 집중도 상한 (%)</label>
                  <input
                    type="number"
                    step="1"
                    value={form.domestic_equity_max ?? 25}
                    onChange={(e) => setForm({ ...form, domestic_equity_max: parseFloat(e.target.value) || 0 })}
                    className={inputCls}
                  />
                </div>
                <div>
                  <label className="block text-slate-700 font-semibold mb-1">전략적 원/달러 환헤지</label>
                  <select
                    value={form.fx_hedge_ratio ?? 50}
                    onChange={(e) => setForm({ ...form, fx_hedge_ratio: Number(e.target.value) })}
                    className={inputCls}
                  >
                    <option value={0}>0% (환오픈 · 자연헤지)</option>
                    <option value={50}>50% (부분 헤지)</option>
                    <option value={100}>100% (완전 헤지)</option>
                  </select>
                </div>
              </div>
            )}
          </div>

          <div className="pt-2 border-t border-slate-200">
            <label className="block text-slate-700 font-semibold mb-1">거버넌스 자율 단계 (SAE J3016)</label>
            <select
              value={form.autonomy_level}
              onChange={(e) => setForm({ ...form, autonomy_level: e.target.value })}
              className={inputCls}
            >
              {AUTONOMY_OPTIONS.map((opt) => (
                <option key={opt.prefix} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="pt-4 border-t border-slate-200 flex items-center justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="px-3.5 py-2 rounded-md border border-slate-300 text-slate-700 hover:bg-slate-50 font-medium"
            >
              취소
            </button>
            <button
              type="submit"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md bg-[#051C2C] hover:bg-slate-800 text-white font-semibold"
            >
              <CheckCircle2 className="h-3.5 w-3.5" />
              <span>저장 및 파이프라인 재실행</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
