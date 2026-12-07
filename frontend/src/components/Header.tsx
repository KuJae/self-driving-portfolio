import React, { useState, useRef, useEffect } from 'react';
import { RefreshCw, SlidersHorizontal, ShieldCheck, ShieldAlert, ChevronDown } from 'lucide-react';
import type { Governance } from '../types';

interface HeaderProps {
  mode: 'nps' | 'paper';
  onChangeMode: (mode: 'nps' | 'paper') => void;
  onOpenIps: () => void;
  onRunPipeline: () => void;
  isRunning: boolean;
  autonomyLevel: string;
  governance?: Governance;
}

export const Header: React.FC<HeaderProps> = ({
  mode,
  onChangeMode,
  onOpenIps,
  onRunPipeline,
  isRunning,
  autonomyLevel,
  governance,
}) => {
  const [govOpen, setGovOpen] = useState(false);
  const govRef = useRef<HTMLDivElement>(null);
  const approved = governance?.status !== 'escalated';

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (govRef.current && !govRef.current.contains(e.target as Node)) {
        setGovOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-40 no-print">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-2.5 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-2.5">
        {/* 1행(모바일/태블릿) · 좌측(데스크톱): 브랜드 타이틀 */}
        <div className="flex items-center justify-between gap-3 min-w-0">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="h-7 w-7 rounded bg-[#051C2C] text-white flex items-center justify-center font-bold text-xs tracking-tighter flex-shrink-0">
              SP
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <h1 className="text-sm sm:text-base font-bold tracking-tight text-slate-900 whitespace-nowrap">
                  The Self-Driving Portfolio
                </h1>
                <span className="px-2 py-0.5 text-[11px] font-medium rounded bg-slate-100 text-slate-600 border border-slate-200 whitespace-nowrap">
                  AI Co-Pilot · {autonomyLevel.split(' ')[0]}
                </span>
              </div>
              <p className="hidden sm:block text-[11px] text-slate-500 truncate mt-0.5">
                {mode === 'nps'
                  ? '국민연금 기준포트폴리오(65/35) 의사결정 지원 · 국내자산 + 실제 KRW=X 연동'
                  : 'Andrew Ang, Nazym Azimbayev & Kim (2026) 원문 재현 · 21모델 · USD'}
              </p>
            </div>
          </div>
        </div>

        {/* 2행(모바일/태블릿) · 우측(데스크톱): 모드 토글 + 거버넌스 + 액션 */}
        <div className="flex flex-wrap items-center justify-between lg:justify-end gap-2">
          <div className="inline-flex rounded-md bg-slate-100 p-0.5 border border-slate-200 text-[11px] font-semibold">
            <button
              type="button"
              onClick={() => onChangeMode('nps')}
              className={`px-2.5 py-1 rounded transition whitespace-nowrap ${
                mode === 'nps'
                  ? 'bg-[#051C2C] text-white shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              국민연금 (8모델·KRW)
            </button>
            <button
              type="button"
              onClick={() => onChangeMode('paper')}
              className={`px-2.5 py-1 rounded transition whitespace-nowrap ${
                mode === 'paper'
                  ? 'bg-[#051C2C] text-white shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              논문 재현 (21모델·USD)
            </button>
          </div>

          <div className="flex items-center gap-1.5">
            {governance && (
              <div className="relative" ref={govRef}>
                <button
                  type="button"
                  onClick={() => setGovOpen((v) => !v)}
                  className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md border text-xs font-medium transition whitespace-nowrap ${
                    approved
                      ? 'bg-emerald-50 border-emerald-200 text-emerald-800 hover:bg-emerald-100/70'
                      : 'bg-rose-50 border-rose-200 text-rose-800 hover:bg-rose-100/70'
                  }`}
                >
                  {approved ? (
                    <ShieldCheck className="h-3.5 w-3.5 text-emerald-600 flex-shrink-0" />
                  ) : (
                    <ShieldAlert className="h-3.5 w-3.5 text-rose-600 flex-shrink-0" />
                  )}
                  <span className="tabular-nums">
                    후보 적격 {governance.eligible_count}/{governance.candidate_count}
                  </span>
                  <ChevronDown className="h-3.5 w-3.5 opacity-60" />
                </button>

                {govOpen && (
                  <div className="absolute right-0 mt-2 w-72 sm:w-96 bg-white border border-slate-200 rounded-lg shadow-xl p-4 text-xs z-50">
                    <div className="flex items-center justify-between pb-2 mb-2 border-b border-slate-100">
                      <span className="font-bold text-slate-900">
                        {approved ? 'IPS 적격 심사 통과' : '위원회 개입 필요'}
                      </span>
                      <button
                        type="button"
                        onClick={() => setGovOpen(false)}
                        className="text-slate-400 hover:text-slate-600"
                      >
                        닫기
                      </button>
                    </div>
                    <p className="text-slate-600 leading-relaxed mb-3">{governance.message}</p>
                    {governance.excluded.length > 0 && (
                      <div className="space-y-1.5 pt-2 border-t border-slate-100 max-h-48 overflow-y-auto">
                        <div className="text-[11px] font-semibold text-slate-500">
                          제외된 후보 ({governance.excluded.length}개)
                        </div>
                        {governance.excluded.map((e) => (
                          <div key={e.key} className="text-[11px] text-slate-600">
                            <span className="font-semibold text-slate-800">{e.name}</span>
                            <span> — {e.violations.join(' · ')}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            <button
              type="button"
              onClick={onOpenIps}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-slate-700 bg-white hover:bg-slate-50 rounded-md border border-slate-300 transition whitespace-nowrap"
            >
              <SlidersHorizontal className="h-3.5 w-3.5 text-slate-500" />
              <span>IPS 설정</span>
            </button>

            <button
              type="button"
              onClick={onRunPipeline}
              disabled={isRunning}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-white bg-[#051C2C] hover:bg-slate-800 disabled:opacity-50 disabled:cursor-not-allowed rounded-md transition whitespace-nowrap"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isRunning ? 'animate-spin' : ''}`} />
              <span>{isRunning ? '실행 중...' : '재실행'}</span>
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};
