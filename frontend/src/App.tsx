import { useState, useEffect, useCallback } from 'react';
import { Header } from './components/Header';
import { OverviewTab } from './components/OverviewTab';
import { VotingTab } from './components/VotingTab';
import { CmaTab } from './components/CmaTab';
import { BoardMemoTab } from './components/BoardMemoTab';
import { BacktestTab } from './components/BacktestTab';
import { IpsModal } from './components/IpsModal';
import type { PipelineResult, IPSConfig, RunHistoryEntry } from './types';
import { LayoutDashboard, Users, Scale, FileText, History, AlertCircle, RefreshCw, ShieldAlert } from 'lucide-react';

const API_BASE_URL = '';
type TabId = 'overview' | 'cma' | 'deliberation' | 'backtest' | 'memo';

const TABS: { id: TabId; label: string; icon: typeof LayoutDashboard }[] = [
  { id: 'overview', label: '종합 포트폴리오', icon: LayoutDashboard },
  { id: 'cma', label: '거시 국면 · CMA', icon: Scale },
  { id: 'deliberation', label: '전략 심의 · 모델 가정', icon: Users },
  { id: 'backtest', label: '실데이터 백테스트', icon: History },
  { id: 'memo', label: '이사회 보고서', icon: FileText },
];

const parseHashTab = (): TabId => {
  const hash = window.location.hash.replace('#', '');
  if (hash === 'voting') return 'deliberation';
  return TABS.some((t) => t.id === hash) ? (hash as TabId) : 'overview';
};

export function App() {
  const [mode, setMode] = useState<'nps' | 'paper'>('nps');
  const [data, setData] = useState<PipelineResult | null>(null);
  const [runHistory, setRunHistory] = useState<RunHistoryEntry[]>([]);
  const [activeMacroPayload, setActiveMacroPayload] = useState<Record<string, unknown> | undefined>(undefined);
  const [loading, setLoading] = useState<boolean>(true);
  const [running, setRunning] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<TabId>(parseHashTab);
  const [activeStage, setActiveStage] = useState<number>(6);
  const [isIpsOpen, setIsIpsOpen] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const navigateTab = useCallback((nextTab: TabId) => {
    setActiveTab(nextTab);
    if (window.location.hash !== `#${nextTab}`) {
      window.history.replaceState(null, '', `#${nextTab}`);
    }
  }, []);

  useEffect(() => {
    const onHashChange = () => setActiveTab(parseHashTab());
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const fetchHistory = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/pipeline/history`);
      if (res.ok) {
        const json = await res.json();
        setRunHistory(json.history || []);
      }
    } catch {
      // ignore non-critical history error
    }
  }, []);

  const fetchLatestRun = async (targetMode: 'nps' | 'paper' = mode) => {
    try {
      setLoading(true);
      setError(null);
      const res = await fetch(`${API_BASE_URL}/api/pipeline/latest?mode=${targetMode}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      setData(json);
      fetchHistory();
    } catch {
      setError('백엔드 서버와 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setActiveMacroPayload(undefined);
    fetchLatestRun(mode);
  }, [mode]);

  const handleChangeMode = (nextMode: 'nps' | 'paper') => {
    if (nextMode === mode) return;
    setMode(nextMode);
  };

  const handleRunPipeline = async (
    customIps?: IPSConfig,
    customMacro?: Record<string, unknown>,
    isScenarioClick = false,
  ) => {
    try {
      setRunning(true);
      setError(null);
      const macroToSend = isScenarioClick ? customMacro : (customMacro ?? activeMacroPayload);
      if (isScenarioClick) {
        setActiveMacroPayload(customMacro);
      }
      const ipsPayload = customIps ? { ...customIps, mode } : data?.ips ? { ...data.ips, mode } : undefined;
      const res = await fetch(`${API_BASE_URL}/api/pipeline/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ips: ipsPayload, mode, custom_macro: macroToSend }),
      });
      if (!res.ok) throw new Error(`실행 실패: ${res.statusText}`);
      const json = await res.json();
      setData(json);
      fetchHistory();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError('파이프라인 실행 중 오류 발생: ' + msg);
    } finally {
      setRunning(false);
    }
  };

  const handleStageSelect = (stageId: number) => {
    setActiveStage(stageId);
    if (stageId === 1 || stageId === 2 || stageId === 3) {
      navigateTab('cma');
    } else if (stageId === 4 || stageId === 5) {
      navigateTab('deliberation');
    } else {
      navigateTab('overview');
    }
  };

  const escalated = data?.governance?.status === 'escalated';

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-slate-900 flex flex-col">
      <Header
        mode={mode}
        onChangeMode={handleChangeMode}
        onOpenIps={() => setIsIpsOpen(true)}
        onRunPipeline={() => handleRunPipeline()}
        isRunning={running}
        autonomyLevel={data?.ips.autonomy_level || 'L3 (조건부 자율화 - 위원회 최종 승인)'}
        governance={data?.governance}
      />

      {/* 단일 메인 내비게이션 탭 */}
      <nav className="bg-white border-b border-slate-200 no-print">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex items-center gap-1 overflow-x-auto">
          {TABS.map(({ id, label, icon: Icon }) => {
            const active = activeTab === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => navigateTab(id)}
                className={`flex items-center gap-1.5 px-3.5 py-3 text-xs font-semibold border-b-2 transition whitespace-nowrap ${
                  active
                    ? 'border-[#051C2C] text-[#051C2C]'
                    : 'border-transparent text-slate-500 hover:text-slate-800 hover:border-slate-300'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{label}</span>
              </button>
            );
          })}
        </div>
      </nav>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {error && (
          <div className="mb-5 p-3.5 rounded-lg bg-amber-50 border border-amber-200 flex items-center justify-between text-xs text-amber-900">
            <div className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 text-amber-600 flex-shrink-0" />
              <span>{error}</span>
            </div>
            <button
              type="button"
              onClick={() => fetchLatestRun(mode)}
              className="px-3 py-1 bg-white border border-amber-300 hover:bg-amber-100 rounded text-amber-900 font-medium"
            >
              재연결
            </button>
          </div>
        )}

        {escalated && data?.governance && (
          <div className="mb-5 p-3.5 rounded-lg bg-rose-50 border border-rose-200 flex items-start gap-2.5 text-xs text-rose-900">
            <ShieldAlert className="h-4 w-4 text-rose-600 flex-shrink-0 mt-0.5" />
            <div>
              <div className="font-bold">위원회 개입 필요 — IPS 적격 권고안 없음</div>
              <p className="mt-0.5 text-rose-800">{data.governance.message}</p>
            </div>
          </div>
        )}

        {loading && !data ? (
          <div className="flex flex-col items-center justify-center py-24 text-slate-500 space-y-3">
            <RefreshCw className="h-6 w-6 text-[#051C2C] animate-spin" />
            <div className="text-sm font-semibold text-slate-800">자율 SAA 파이프라인 불러오는 중...</div>
            <p className="text-xs text-slate-500">CMA 기대수익 · OAS 공분산 · 포트폴리오 최적화 · 동적 보르다 투표</p>
          </div>
        ) : data ? (
          <div>
            {activeTab === 'overview' && (
              <OverviewTab
                data={data}
                activeStage={activeStage}
                onSelectStage={handleStageSelect}
                runHistory={runHistory}
              />
            )}
            {activeTab === 'cma' && (
              <CmaTab
                data={data}
                isRunning={running}
                onSelectScenario={(macroPayload) => handleRunPipeline(undefined, macroPayload, true)}
              />
            )}
            {activeTab === 'deliberation' && <VotingTab data={data} />}
            {activeTab === 'backtest' && <BacktestTab data={data} />}
            {activeTab === 'memo' && <BoardMemoTab data={data} />}
          </div>
        ) : null}
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 px-4 text-center text-[11px] text-slate-500 space-y-1 no-print">
        <div>
          The Self-Driving Portfolio · 기관용 SAA 의사결정 지원 시스템 (AI Co-Pilot) · Base Paper: Andrew Ang, Nazym Azimbayev, Andrey Kim (2026)
        </div>
        <div className="text-slate-400">
          데이터 기준: Yahoo Finance 월간 수정 총수익률 (2013-07 ~ 2026-09) 및 원/달러 환율(KRW=X) · 과거 성과는 미래 수익을 보장하지 않습니다.
        </div>
      </footer>

      {data && (
        <IpsModal
          isOpen={isIpsOpen}
          onClose={() => setIsIpsOpen(false)}
          ips={data.ips}
          onSaveAndRun={(newIps) => handleRunPipeline(newIps)}
        />
      )}
    </div>
  );
}

export default App;
