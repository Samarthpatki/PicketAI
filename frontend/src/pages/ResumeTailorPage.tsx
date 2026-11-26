import React, { useState } from 'react';
import { FileText, Sparkles, Copy, Download, AlertCircle } from 'lucide-react';
import { apiClient } from '../api/client';

export const ResumeTailorPage: React.FC = () => {
  const [jobDescription, setJobDescription] = useState('');
  const [targetRole, setTargetRole] = useState('ai');
  const [companyName, setCompanyName] = useState('');
  const [isTailoring, setIsTailoring] = useState(false);
  const [tailoredOutput, setTailoredOutput] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const handleTailor = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsTailoring(true);
    setTailoredOutput(null);

    try {
      const res = await apiClient.post('/agents/tailor-resume', {
        job_description: jobDescription,
        target_role: targetRole,
        company_name: companyName || undefined,
      });

      if (res.data?.tailored_latex_resume) {
        setTailoredOutput(res.data.tailored_latex_resume);
      } else {
        setError('No output was received from the tailoring engine.');
      }
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        'Unable to complete resume customization. Verify that your API key is configured in backend/.env'
      );
    } finally {
      setIsTailoring(false);
    }
  };

  const copyContent = () => {
    if (tailoredOutput) {
      navigator.clipboard.writeText(tailoredOutput);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const downloadFile = () => {
    if (tailoredOutput) {
      const blob = new Blob([tailoredOutput], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Samarth_Patki_Resume_${targetRole.toUpperCase()}_Tailored.tex`;
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <FileText className="w-5 h-5 text-blue-400" />
            Targeted Resume Studio
          </h2>
          <p className="text-xs text-slate-400">
            Automatically tailor your career narrative, highlighted projects, and skills to align with target role requirements.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Form Card */}
        <div className="rounded-xl border border-border bg-surface p-6 space-y-4">
          <h3 className="text-sm font-semibold text-white">Target Position & Requirements</h3>

          <form onSubmit={handleTailor} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Target Specialization
                </label>
                <select
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                  className="w-full bg-slate-900 border border-border rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-blue-500 cursor-pointer"
                >
                  <option value="ai">AI & Systems Engineer</option>
                  <option value="fullstack">Full-Stack Engineer</option>
                  <option value="mobile">Mobile Systems (Android / Flutter)</option>
                  <option value="master">Executive Master Profile</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Company / Organization (Optional)
                </label>
                <input
                  type="text"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="e.g. Stripe, OpenAI, HealthTech Inc."
                  className="w-full bg-slate-900 border border-border rounded-lg px-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Job Description & Role Requirements
              </label>
              <textarea
                required
                rows={12}
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                placeholder="Paste the job description, core requirements, and responsibilities here..."
                className="w-full bg-slate-900 border border-border rounded-lg p-3 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500 font-mono leading-relaxed resize-none"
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
              disabled={isTailoring || jobDescription.length < 20}
              className="w-full py-2.5 px-4 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-medium text-xs flex items-center justify-center gap-2 shadow-lg shadow-blue-500/20 transition-all disabled:opacity-50 cursor-pointer"
            >
              {isTailoring ? (
                <>
                  <div className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                  <span>Aligning Profile with Target Position...</span>
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  <span>Generate Tailored Resume</span>
                </>
              )}
            </button>
          </form>
        </div>

        {/* Output Viewer Card */}
        <div className="rounded-xl border border-border bg-surface p-6 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-border">
            <h3 className="text-sm font-semibold text-white">Targeted Professional Resume</h3>
            {tailoredOutput && (
              <div className="flex items-center gap-2">
                <button
                  onClick={copyContent}
                  className="px-2.5 py-1 rounded bg-blue-600/20 text-blue-400 hover:bg-blue-600/30 border border-blue-500/30 text-xs flex items-center gap-1.5 transition-colors cursor-pointer"
                >
                  <Copy className="w-3.5 h-3.5" />
                  <span>{copied ? 'Copied!' : 'Copy Document'}</span>
                </button>
                <button
                  onClick={downloadFile}
                  className="px-2.5 py-1 rounded bg-surface hover:bg-slate-800 text-slate-300 border border-border text-xs flex items-center gap-1.5 transition-colors cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Export Source</span>
                </button>
              </div>
            )}
          </div>

          <div className="flex-1 bg-slate-950 border border-border rounded-lg p-4 font-mono text-xs text-slate-300 overflow-auto max-h-[500px]">
            {tailoredOutput ? (
              <pre className="whitespace-pre-wrap">{tailoredOutput}</pre>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-center p-8 text-slate-500">
                <FileText className="w-10 h-10 mb-2 opacity-30" />
                <p className="text-xs">
                  Your customized target resume will appear here once the alignment pipeline completes.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
