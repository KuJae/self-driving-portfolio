import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Copy, Printer, CheckCircle2, ShieldCheck, ShieldAlert } from 'lucide-react';
import type { PipelineResult } from '../types';

interface BoardMemoTabProps {
  data: PipelineResult;
}

export const BoardMemoTab: React.FC<BoardMemoTabProps> = ({ data }) => {
  const [copied, setCopied] = React.useState(false);
  const approved = data.governance?.status !== 'escalated';
  const isNps = (data.mode || data.ips.mode) === 'nps';

  const handleCopy = () => {
    navigator.clipboard.writeText(data.board_memo);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      {/* 상단 툴바 (인쇄 시 숨김) */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-slate-200 rounded-lg px-4 py-3 text-xs no-print">
        <div className="flex items-center gap-2 text-slate-700 font-medium">
          <ShieldCheck className="h-4 w-4 text-emerald-600 flex-shrink-0" />
          <span>
            기관 수탁자 책임(Fiduciary Duty) 거버넌스 보고서 · {data.ips.autonomy_level.split(' ')[0]} ·{' '}
            {isNps ? '국민연금 실무 모드' : '논문 재현 모드'}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 font-medium transition whitespace-nowrap"
          >
            <Copy className="h-3.5 w-3.5 text-slate-500" />
            <span>{copied ? '복사 완료' : '전문 복사'}</span>
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-[#051C2C] hover:bg-slate-800 text-white font-semibold transition whitespace-nowrap"
          >
            <Printer className="h-3.5 w-3.5" />
            <span>A4 인쇄 / PDF 저장</span>
          </button>
        </div>
      </div>

      {/* A4 기관 보고서 본문 */}
      <article className="bg-white border border-slate-200 rounded-lg overflow-hidden shadow-sm print:border-0 print:shadow-none">
        <div className="h-1.5 bg-[#051C2C]" />
        <div className="p-6 sm:p-10 text-slate-800 leading-relaxed">
          <div className="border-b border-slate-200 pb-5 mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div className="text-[11px] uppercase tracking-widest text-blue-700 font-bold mb-1">
                Investment Committee Governance Memorandum
              </div>
              <h2 className="text-xl sm:text-2xl font-bold text-slate-900 tracking-tight">
                {isNps
                  ? '국민연금 기금운용위원회 심의 보고서 (Board Memo)'
                  : '이사회 및 투자위원회 심의 보고서 (Board Memo)'}
              </h2>
            </div>
            <div
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border text-xs font-semibold self-start sm:self-auto whitespace-nowrap ${
                approved
                  ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                  : 'bg-rose-50 border-rose-200 text-rose-800'
              }`}
            >
              {approved ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              ) : (
                <ShieldAlert className="h-4 w-4 text-rose-600" />
              )}
              <span>{approved ? 'CRO 적격성 보증 완료' : '위원회 개입 필요'}</span>
            </div>
          </div>

          <div className="text-xs sm:text-sm text-slate-700">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                h1: ({ children }) => (
                  <h1 className="text-base sm:text-lg font-bold text-slate-900 mb-3 pb-2 border-b border-slate-100">
                    {children}
                  </h1>
                ),
                h2: ({ children }) => (
                  <h2 className="text-sm sm:text-base font-bold text-[#051C2C] mt-6 mb-2.5">{children}</h2>
                ),
                h3: ({ children }) => (
                  <h3 className="text-sm font-bold text-[#051C2C] mt-6 mb-2.5 flex items-center gap-2">
                    <span className="inline-block w-1 h-4 bg-blue-700 rounded-sm" />
                    <span>{children}</span>
                  </h3>
                ),
                p: ({ children }) => <p className="mb-3 leading-7 text-slate-700">{children}</p>,
                ul: ({ children }) => <ul className="list-disc pl-5 mb-4 space-y-1.5 text-slate-700">{children}</ul>,
                ol: ({ children }) => <ol className="list-decimal pl-5 mb-4 space-y-1.5 text-slate-700">{children}</ol>,
                li: ({ children }) => <li className="leading-6 tabular-nums">{children}</li>,
                strong: ({ children }) => <strong className="font-bold text-slate-900">{children}</strong>,
                hr: () => <hr className="my-5 border-slate-200" />,
                blockquote: ({ children }) => (
                  <blockquote className="my-4 p-3.5 rounded-md bg-rose-50 border-l-4 border-rose-600 text-rose-900 text-xs">
                    {children}
                  </blockquote>
                ),
              }}
            >
              {data.board_memo}
            </ReactMarkdown>
          </div>

          <div className="mt-10 pt-6 border-t border-slate-200 grid grid-cols-1 sm:grid-cols-2 gap-6 text-xs text-slate-600">
            <div className="space-y-1">
              <div className="font-bold text-slate-900">자율 최고투자책임자 (CIO Agent)</div>
              <div>멀티 에이전트 합의 계층 · 역추적오차(Inverse TE) 가중 앙상블</div>
              <div className="font-mono text-[11px] text-slate-400">생성 기준: {data.timestamp}</div>
            </div>
            <div className="space-y-1 sm:text-right">
              <div className="font-bold text-slate-900">자율 최고리스크책임자 (CRO Agent)</div>
              <div>투자원칙보고서(IPS) 정량 리스크 감사 엔진</div>
              <div className={`font-mono text-[11px] font-semibold tabular-nums ${approved ? 'text-emerald-700' : 'text-rose-700'}`}>
                {approved
                  ? `적격 통과: ${data.governance?.eligible_count ?? 6}/${data.governance?.candidate_count ?? 6}개 모델`
                  : 'IPS 한도 초과 감지 — 인간 위원회 검토 필요'}
              </div>
            </div>
          </div>
        </div>
      </article>
    </div>
  );
};
