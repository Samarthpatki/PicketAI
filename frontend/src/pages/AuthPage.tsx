import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { Lock, Mail, User, ArrowRight, ShieldCheck, Cpu, Sparkles } from 'lucide-react';

export const AuthPage: React.FC = () => {
  const { login, register, isLoading } = useAuth();
  const [isRegisterMode, setIsRegisterMode] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      if (isRegisterMode) {
        await register(email, password, fullName);
      } else {
        await login(email, password);
      }
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Authentication failed. Please verify credentials.';
      setError(typeof msg === 'string' ? msg : JSON.stringify(msg));
    }
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-6 relative overflow-hidden">
      {/* Background Ambient Glows */}
      <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-blue-600/10 rounded-full blur-3xl pointer-events-none"></div>
      <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-indigo-600/10 rounded-full blur-3xl pointer-events-none"></div>

      <div className="max-w-4xl w-full grid grid-cols-1 md:grid-cols-2 rounded-2xl border border-border bg-surface/95 shadow-2xl backdrop-blur-xl overflow-hidden relative z-10">
        {/* Left Side: Enterprise Platform Overview */}
        <div className="p-8 md:p-12 bg-gradient-to-br from-surface via-slate-900 to-blue-950/40 border-b md:border-b-0 md:border-r border-border flex flex-col justify-between">
          <div>
            <div className="w-12 h-12 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center text-white font-bold text-2xl shadow-lg shadow-blue-500/25 mb-6">
              P
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight mb-2">
              PicketAI
            </h1>
            <p className="text-sm text-slate-400 leading-relaxed mb-8">
              Autonomous Talent & Client Outreach Platform. Tailors professional resumes, synthesizes high-value B2B proposals, and automates career pipelines.
            </p>

            <div className="space-y-4 text-xs text-slate-300">
              <div className="flex items-start gap-3">
                <div className="p-1.5 rounded-md bg-blue-500/10 border border-blue-500/20 text-blue-400 mt-0.5">
                  <Cpu className="w-4 h-4" />
                </div>
                <div>
                  <span className="font-semibold text-white">Intelligent Multi-Agent Workflows</span>
                  <p className="text-slate-400">Autonomous routing and deep contextual alignment for job roles and client opportunities.</p>
                </div>
              </div>

              <div className="flex items-start gap-3">
                <div className="p-1.5 rounded-md bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 mt-0.5">
                  <Sparkles className="w-4 h-4" />
                </div>
                <div>
                  <span className="font-semibold text-white">Grounded Career Knowledge Base</span>
                  <p className="text-slate-400">Ensures all claims cite verified projects, metrics, and domain case studies.</p>
                </div>
              </div>

              <div className="flex items-start gap-3">
                <div className="p-1.5 rounded-md bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 mt-0.5">
                  <ShieldCheck className="w-4 h-4" />
                </div>
                <div>
                  <span className="font-semibold text-white">Enterprise-Grade Security</span>
                  <p className="text-slate-400">End-to-end encrypted sessions and secure data persistence.</p>
                </div>
              </div>
            </div>
          </div>

          <div className="pt-8 text-xs text-slate-500 border-t border-slate-800 mt-8">
            PicketAI Enterprise Operations • Production Release
          </div>
        </div>

        {/* Right Side: Auth Form */}
        <div className="p-8 md:p-12 flex flex-col justify-center bg-surface">
          <div className="flex items-center justify-between mb-8">
            <h2 className="text-xl font-bold text-white">
              {isRegisterMode ? 'Create Account' : 'Welcome Back'}
            </h2>
            <div className="flex bg-slate-900 border border-border rounded-lg p-0.5">
              <button
                type="button"
                onClick={() => { setIsRegisterMode(false); setError(null); }}
                className={`px-3 py-1 text-xs rounded-md font-medium transition-all cursor-pointer ${!isRegisterMode ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
                  }`}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => { setIsRegisterMode(true); setError(null); }}
                className={`px-3 py-1 text-xs rounded-md font-medium transition-all cursor-pointer ${isRegisterMode ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
                  }`}
              >
                Register
              </button>
            </div>
          </div>

          {error && (
            <div className="mb-6 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-xs">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {isRegisterMode && (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Full Name
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Samarth Patki"
                    className="w-full bg-slate-900/80 border border-border rounded-lg pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-blue-500 transition-colors"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="patkisamarth@gmail.com"
                  className="w-full bg-slate-900/80 border border-border rounded-lg pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-blue-500 transition-colors"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full bg-slate-900/80 border border-border rounded-lg pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-blue-500 transition-colors"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full mt-6 py-2.5 px-4 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-medium text-sm flex items-center justify-center gap-2 shadow-lg shadow-blue-500/20 transition-all disabled:opacity-50 cursor-pointer"
            >
              {isLoading ? (
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
              ) : (
                <>
                  <span>{isRegisterMode ? 'Create Account' : 'Authenticate & Enter'}</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-500">
            Enterprise encryption & session authentication
          </p>
        </div>
      </div>
    </div>
  );
};
