import React from 'react';
import { RefreshCw, CheckCircle2 } from 'lucide-react';
import type { NavTab } from './Sidebar';

interface HeaderProps {
  activeTab: NavTab;
  onRefresh?: () => void;
  isRefreshing?: boolean;
}

export const Header: React.FC<HeaderProps> = ({ activeTab, onRefresh, isRefreshing }) => {
  const titles: Record<NavTab, { title: string; subtitle: string }> = {
    dashboard: {
      title: 'Executive Dashboard',
      subtitle: 'System telemetry, active workflows, and knowledge metrics',
    },
    jobs: {
      title: 'Job Search & Automated Applications',
      subtitle: 'Discover roles across target career portals, analyze skill gaps, and apply with tailored resumes',
    },
    knowledge: {
      title: 'Enterprise Knowledge Repository',
      subtitle: 'Central repository of verified career achievements, case studies, and documents',
    },
    resume: {
      title: 'Targeted Resume Studio',
      subtitle: 'Align career achievements and skills to target job requirements with ATS precision',
    },
    outreach: {
      title: 'Client Acquisition & Proposals',
      subtitle: 'Generate high-converting, personalized B2B outreach proposals grounded in verified case studies',
    },
    chat: {
      title: 'AI Executive Assistant',
      subtitle: 'Strategic conversational interface for career positioning and client engagement',
    },
  };

  const { title, subtitle } = titles[activeTab] || titles.dashboard;

  return (
    <header className="h-16 border-b border-border bg-surface/80 backdrop-blur-md px-8 flex items-center justify-between sticky top-0 z-10">
      <div>
        <h2 className="text-base font-semibold text-white tracking-wide">{title}</h2>
        <p className="text-xs text-slate-400">{subtitle}</p>
      </div>

      <div className="flex items-center gap-4">
        {onRefresh && (
          <button
            onClick={onRefresh}
            disabled={isRefreshing}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-border bg-surface hover:border-slate-600 text-xs text-slate-300 transition-colors disabled:opacity-50 cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? 'animate-spin text-blue-400' : ''}`} />
            <span>Synchronize Data</span>
          </button>
        )}

        <div className="flex items-center gap-2 bg-slate-900/90 border border-border rounded-lg px-3 py-1.5 shadow-sm">
          <div className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            <span className="text-xs text-slate-300 font-medium">All Systems Operational</span>
          </div>
          <span className="text-slate-700 text-xs">|</span>
          <div className="flex items-center gap-1 text-xs text-blue-400 font-medium">
            <CheckCircle2 className="w-3.5 h-3.5 text-blue-400" />
            <span>AI Engine Ready</span>
          </div>
        </div>
      </div>
    </header>
  );
};
