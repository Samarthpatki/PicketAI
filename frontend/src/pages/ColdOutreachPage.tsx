import React, { useState } from 'react';
import { Send, Sparkles, Copy, AlertCircle, Building2, Globe } from 'lucide-react';
import { apiClient } from '../api/client';

export const ColdOutreachPage: React.FC = () => {
  const [companyName, setCompanyName] = useState('');
  const [clientDomain, setClientDomain] = useState('AI & Data Infrastructure');
  const [notes, setNotes] = useState('');
  const [targetRole, setTargetRole] = useState('ai');
  const [isGenerating, setIsGenerating] = useState(false);
  const [emailDraft, setEmailDraft] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsGenerating(true);
    setEmailDraft(null);

    try {
      const res = await apiClient.post('/agents/cold-outreach', {
        company_name: companyName,
        client_domain: clientDomain,
        notes: notes,
        target_role: targetRole,
      });

      if (res.data?.cold_email_draft) {
        setEmailDraft(res.data.cold_email_draft);
      } else {
        setError('No proposal was generated.');
      }
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        'Failed to generate client proposal. Verify that your API key is configured in backend/.env'
      );
    } finally {
      setIsGenerating(false);
    }
  };

  const copyEmail = () => {
    if (emailDraft) {
      navigator.clipboard.writeText(emailDraft);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Send className="w-5 h-5 text-blue-400" />
            Client Acquisition & Proposals
          </h2>
          <p className="text-xs text-slate-400">
            Generate high-converting, personalized B2B outreach proposals grounded in your verified project case studies.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Form Card */}
        <div className="rounded-xl border border-border bg-surface p-6 space-y-4">
          <h3 className="text-sm font-semibold text-white">Target Organization & Scope</h3>

          <form onSubmit={handleGenerate} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Target Organization / Client Name
              </label>
              <div className="relative">
                <Building2 className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
                <input
                  type="text"
                  required
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="e.g. Acme Health, AgriCorp, FinTech Labs"
                  className="w-full bg-slate-900 border border-border rounded-lg pl-9 pr-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Industry / Domain
                </label>
                <div className="relative">
                  <Globe className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    required
                    value={clientDomain}
                    onChange={(e) => setClientDomain(e.target.value)}
                    placeholder="e.g. HealthTech, LegalTech, AgriTech"
                    className="w-full bg-slate-900 border border-border rounded-lg pl-9 pr-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Solution Focus
                </label>
                <select
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                  className="w-full bg-slate-900 border border-border rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-blue-500 cursor-pointer"
                >
                  <option value="ai">AI / GenAI & Ingestion Systems</option>
                  <option value="fullstack">Enterprise SaaS Architecture</option>
                  <option value="mobile">Connected Mobile Platforms</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Client Pain Points / Strategic Focus
              </label>
              <textarea
                rows={6}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Mention specific pain points (e.g. Multi-format document ingestion, real-time agronomic data pipelines, high inference costs, or latency bottlenecks)..."
                className="w-full bg-slate-900 border border-border rounded-lg p-3 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500 font-mono resize-none"
              ></textarea>
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-xs flex items-start gap-2">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={isGenerating || !companyName}
              className="w-full py-2.5 px-4 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-medium text-xs flex items-center justify-center gap-2 shadow-lg shadow-blue-500/20 transition-all disabled:opacity-50 cursor-pointer"
            >
              {isGenerating ? (
                <>
                  <div className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                  <span>Synthesizing Tailored Proposal...</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  <span>Generate Personalized Proposal</span>
                </>
              )}
            </button>
          </form>
        </div>

        {/* Output Viewer Card */}
        <div className="rounded-xl border border-border bg-surface p-6 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-border">
            <h3 className="text-sm font-semibold text-white">Generated Strategic Proposal</h3>
            {emailDraft && (
              <button
                onClick={copyEmail}
                className="px-2.5 py-1 rounded bg-blue-600/20 text-blue-400 hover:bg-blue-600/30 border border-blue-500/30 text-xs flex items-center gap-1.5 transition-colors cursor-pointer"
              >
                <Copy className="w-3.5 h-3.5" />
                <span>{copied ? 'Copied!' : 'Copy Proposal'}</span>
              </button>
            )}
          </div>

          <div className="flex-1 bg-slate-950 border border-border rounded-lg p-4 text-xs text-slate-200 overflow-auto max-h-[500px] leading-relaxed">
            {emailDraft ? (
              <div className="whitespace-pre-wrap">{emailDraft}</div>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-center p-8 text-slate-500">
                <Send className="w-10 h-10 mb-2 opacity-30" />
                <p className="text-xs">
                  Your customized pitch citing the Enterprise Ingestion Pipeline, Kisan Setu, or FinSense will appear here.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
