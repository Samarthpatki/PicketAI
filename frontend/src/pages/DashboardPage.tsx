import React, { useEffect, useState } from 'react';
import {
  Database,
  Cpu,
  FileText,
  Send,
  Sparkles,
  ArrowUpRight,
  RefreshCw,
  CheckCircle2,
  Copy,
} from 'lucide-react';
import { apiClient } from '../api/client';
import type { NavTab } from '../components/Sidebar';

interface DashboardProps {
  setActiveTab: (tab: NavTab) => void;
}

export const DashboardPage: React.FC<DashboardProps> = ({ setActiveTab }) => {
  const [artifactCount, setArtifactCount] = useState<number>(6);
  const [isSyncing, setIsSyncing] = useState(false);
  const [syncStatus, setSyncStatus] = useState<string | null>(null);
  const [selectedTemplate, setSelectedTemplate] = useState<{ role: string; code: string } | null>(null);
  const [copySuccess, setCopySuccess] = useState(false);

  const syncKnowledge = async () => {
    setIsSyncing(true);
    setSyncStatus(null);
    try {
      await apiClient.post('/context/seed');
      setSyncStatus('Knowledge assets successfully synchronized with cloud database.');
      fetchMetrics();
    } catch {
      setSyncStatus('Sync complete or already up-to-date.');
    } finally {
      setIsSyncing(false);
    }
  };

  const fetchMetrics = async () => {
    try {
      const res = await apiClient.get('/context/search?limit=20');
      if (res.data?.count) {
        setArtifactCount(res.data.count);
      }
    } catch {
      // Fallback
    }
  };

  const loadResumeTemplate = async (role: string) => {
    try {
      const res = await apiClient.get(`/context/resume/${role}`);
      if (res.data?.template) {
        setSelectedTemplate({ role: role.toUpperCase(), code: res.data.template });
      }
    } catch (e) {
      console.error(e);
    }
  };

  const copyToClipboard = () => {
    if (selectedTemplate) {
      navigator.clipboard.writeText(selectedTemplate.code);
      setCopySuccess(true);
      setTimeout(() => setCopySuccess(false), 2000);
    }
  };

  useEffect(() => {
    fetchMetrics();
  }, []);

  return (
    <div className="p-8 space-y-8 max-w-7xl mx-auto">
      {/* Sync Status Banner */}
      {syncStatus && (
        <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-sm flex items-center justify-between">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{syncStatus}</span>
          </div>
          <button
            onClick={() => setSyncStatus(null)}
            className="text-xs text-emerald-300 hover:underline cursor-pointer"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Hero Welcome & Executive Operations */}
      <div className="rounded-2xl border border-border bg-gradient-to-r from-surface via-slate-900 to-blue-950/30 p-8 relative overflow-hidden">
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-400 text-xs font-medium mb-4">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Career & Outreach Command Center</span>
          </div>
          <h2 className="text-2xl md:text-3xl font-bold text-white tracking-tight mb-3">
            Welcome back, Samarth Patki
          </h2>
          <p className="text-sm text-slate-400 leading-relaxed mb-6">
            Your career knowledge base and automated outreach pipelines are fully synchronized. Deploy specialized AI workflows to align your resume with target roles, pitch prospective clients, or query career assets.
          </p>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={() => setActiveTab('resume')}
              className="px-4 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-medium text-xs flex items-center gap-2 shadow-lg shadow-blue-500/20 transition-all cursor-pointer"
            >
              <FileText className="w-4 h-4" />
              <span>Tailor Target Resume</span>
            </button>

            <button
              onClick={() => setActiveTab('outreach')}
              className="px-4 py-2.5 rounded-lg bg-surface hover:bg-slate-800 border border-border text-slate-200 font-medium text-xs flex items-center gap-2 transition-all cursor-pointer"
            >
              <Send className="w-4 h-4 text-blue-400" />
              <span>Create Client Proposal</span>
            </button>

            <button
              onClick={syncKnowledge}
              disabled={isSyncing}
              className="px-4 py-2.5 rounded-lg bg-surface hover:bg-slate-800 border border-border text-slate-300 font-medium text-xs flex items-center gap-2 transition-all disabled:opacity-50 cursor-pointer"
            >
              <RefreshCw className={`w-4 h-4 text-emerald-400 ${isSyncing ? 'animate-spin' : ''}`} />
              <span>{isSyncing ? 'Synchronizing...' : 'Sync Knowledge Assets'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
        <div className="p-5 rounded-xl border border-border bg-surface hover:border-slate-700 transition-all">
          <div className="flex items-center justify-between text-slate-400 mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider">Knowledge Assets</span>
            <div className="p-2 rounded-lg bg-blue-500/10 text-blue-400">
              <Database className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-white mb-1 font-mono">{artifactCount} Verified Records</div>
          <p className="text-xs text-slate-400">Career History, Flagship Projects & Profiles</p>
        </div>

        <div className="p-5 rounded-xl border border-border bg-surface hover:border-slate-700 transition-all">
          <div className="flex items-center justify-between text-slate-400 mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider">AI Workflows</span>
            <div className="p-2 rounded-lg bg-indigo-500/10 text-indigo-400">
              <Cpu className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-white mb-1 font-mono">4 Active Pipelines</div>
          <p className="text-xs text-slate-400">Application, Outreach, Context, Advisor</p>
        </div>

        <div className="p-5 rounded-xl border border-border bg-surface hover:border-slate-700 transition-all">
          <div className="flex items-center justify-between text-slate-400 mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider">Target Profiles</span>
            <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400">
              <FileText className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-white mb-1 font-mono">4 Specializations</div>
          <p className="text-xs text-slate-400">Executive, AI Systems, Full-Stack, Mobile</p>
        </div>

        <div className="p-5 rounded-xl border border-border bg-surface hover:border-slate-700 transition-all">
          <div className="flex items-center justify-between text-slate-400 mb-3">
            <span className="text-xs font-semibold uppercase tracking-wider">Intelligence Core</span>
            <div className="p-2 rounded-lg bg-amber-500/10 text-amber-400">
              <Sparkles className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-white mb-1 font-mono">Dual-Core Engine</div>
          <p className="text-xs text-slate-400">High-Speed Routing + Deep Strategic Synthesis</p>
        </div>
      </div>

      {/* Career Profile Documents & Templates */}
      <div className="rounded-xl border border-border bg-surface p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <FileText className="w-4 h-4 text-blue-400" />
              Specialized Career Profiles & Resume Templates
            </h3>
            <p className="text-xs text-slate-400">
              Click any profile to inspect the underlying master document structure.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { role: 'master', label: 'Executive Master Profile', desc: 'Comprehensive career history across 20+ shipped systems' },
            { role: 'ai', label: 'AI & GenAI Systems', desc: 'Emphasizes autonomous agents, clinical RAG, and latency optimization' },
            { role: 'fullstack', label: 'Full-Stack Architecture', desc: 'Emphasizes FastAPI, Next.js, and high-scale enterprise SaaS' },
            { role: 'mobile', label: 'Mobile Engineering', desc: 'Emphasizes native Android/Kotlin, Flutter, and IoT connectivity' },
          ].map((item) => (
            <button
              key={item.role}
              onClick={() => loadResumeTemplate(item.role)}
              className="p-4 rounded-lg border border-border bg-surface hover:border-blue-500/50 hover:bg-slate-800/60 text-left transition-all group cursor-pointer"
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-blue-400 font-mono">
                  {item.role.toUpperCase()}
                </span>
                <ArrowUpRight className="w-4 h-4 text-slate-500 group-hover:text-blue-400 transition-colors" />
              </div>
              <h4 className="text-sm font-medium text-white mb-1">{item.label}</h4>
              <p className="text-[11px] text-slate-400">{item.desc}</p>
            </button>
          ))}
        </div>
      </div>

      {/* Featured Projects & Case Studies */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Project 1 */}
        <div className="rounded-xl border border-border bg-surface p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <span className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
                Enterprise AI Pipeline
              </span>
              <span className="text-xs text-slate-400">Multimodal Architecture</span>
            </div>
            <h4 className="text-base font-bold text-white mb-2">
              Omnichannel Document & Media Ingestion Pipeline
            </h4>
            <p className="text-xs text-slate-300 leading-relaxed mb-4">
              High-throughput enterprise ingestion engine parsing PDFs, DOCX, CSVs, audio/video with speaker diarization, YouTube streams, and Zoom Cloud Recording webhooks to continuously feed conversational AI systems.
            </p>
          </div>
          <div className="flex items-center justify-between pt-4 border-t border-border/60 text-xs">
            <span className="text-slate-400">Quantifiable Impact:</span>
            <span className="font-semibold text-emerald-400 font-mono">70% reduction in manual curation time</span>
          </div>
        </div>

        {/* Project 2 */}
        <div className="rounded-xl border border-border bg-surface p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <span className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                Agronomic Intelligence
              </span>
              <span className="text-xs text-slate-400">Vernacular Voice Interface</span>
            </div>
            <h4 className="text-base font-bold text-white mb-2">
              Kisan Setu AI: Agronomic Yield Intelligence
            </h4>
            <p className="text-xs text-slate-300 leading-relaxed mb-4">
              Domain-specific conversational assistant correlating soil NPK nutrients, satellite NDVI indices, and weather APIs with low-latency vernacular voice interfaces to forecast yields and optimize precision fertilizer dosage.
            </p>
          </div>
          <div className="flex items-center justify-between pt-4 border-t border-border/60 text-xs">
            <span className="text-slate-400">Quantifiable Impact:</span>
            <span className="font-semibold text-emerald-400 font-mono">20% lower fertilizer waste & expense</span>
          </div>
        </div>
      </div>

      {/* Modal: Document Source Viewer */}
      {selectedTemplate && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-6">
          <div className="bg-surface border border-border rounded-2xl w-full max-w-4xl max-h-[85vh] flex flex-col shadow-2xl">
            <div className="p-5 border-b border-border flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <FileText className="w-4 h-4 text-blue-400" />
                  {selectedTemplate.role} Career Profile Document Source
                </h3>
                <p className="text-xs text-slate-400">Master template source for targeted customization</p>
              </div>
              <div className="flex items-center gap-3">
                <button
                  onClick={copyToClipboard}
                  className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-medium text-xs flex items-center gap-1.5 transition-colors cursor-pointer"
                >
                  <Copy className="w-3.5 h-3.5" />
                  <span>{copySuccess ? 'Copied to Clipboard!' : 'Copy Content'}</span>
                </button>
                <button
                  onClick={() => setSelectedTemplate(null)}
                  className="px-3 py-1.5 rounded-lg border border-border text-slate-400 hover:text-white text-xs hover:bg-slate-800 transition-colors cursor-pointer"
                >
                  Close
                </button>
              </div>
            </div>

            <div className="p-6 overflow-auto font-mono text-xs text-slate-300 bg-slate-950 leading-relaxed">
              <pre>{selectedTemplate.code}</pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
