import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { CricketEmblem } from '../components/CricketIcons';

export const AuthPage: React.FC<{ mode: 'login' | 'signup' }> = ({ mode }) => {
  const { login, signup } = useAuth();
  const navigate = useNavigate();
  const isSignup = mode === 'signup';

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (isSignup && name.trim().length < 2) {
      setError('Please enter your name (at least 2 characters).');
      return;
    }
    if (!email.includes('@')) {
      setError('Please enter a valid email address.');
      return;
    }
    if (password.length < (isSignup ? 6 : 1)) {
      setError('Password must be at least 6 characters.');
      return;
    }

    setSubmitting(true);
    try {
      if (isSignup) {
        await signup(name.trim(), email.trim(), password);
      } else {
        await login(email.trim(), password);
      }
      navigate('/match/demo');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="mx-auto flex min-h-[calc(100vh-64px)] max-w-5xl items-center px-4 py-10 sm:px-6">
      <div className="grid w-full overflow-hidden rounded-2xl border border-emerald-700/45 bg-[#060f0c]/78 shadow-2xl shadow-black/75 backdrop-blur-md md:grid-cols-2">
        {/* Left Cricket Stadium Visual Panel */}
        <div className="relative hidden min-h-[460px] flex-col justify-end p-8 md:flex">
          <img
            src="/images/cricket-kit.jpg"
            alt="Cricket gear on the outfield at sunset"
            className="absolute inset-0 h-full w-full object-cover object-center"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-[#060a08] via-[#060a08]/45 to-[#060a08]/25" />
          <div className="relative">
            <span className="inline-flex items-center gap-1.5 rounded bg-amber-500/20 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-200 ring-1 ring-inset ring-amber-400/35">
              Match Day Pass
            </span>
            <h2 className="mt-3 font-display text-2xl font-extrabold text-white">
              Step into the pavilion.
            </h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-200">
              Lock in next-over predictions, climb the live leaderboard, answer Cricket IQ trivia,
              and cheer with fans in the moderated Fan Zone.
            </p>
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="p-6 sm:p-10">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-950 ring-1 ring-emerald-500/35">
              <CricketEmblem className="h-5.5 w-5.5" />
            </div>
            <span className="font-display text-lg font-extrabold text-white">Krikbuzz Live</span>
          </div>

          <h1 className="mt-6 font-display text-2xl font-bold text-white">
            {isSignup ? 'Create your fan account' : 'Welcome back to the game'}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            {isSignup
              ? 'Join live over predictions, Fan Zone chat, and Cricket IQ.'
              : 'Sign in to predict overs, chat live, and track your rank.'}
          </p>

          {error && (
            <div className="mt-4 flex items-start gap-2 rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2.5 text-xs text-red-300">
              <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            {isSignup && (
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-300">Full name</label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Rohan Sharma"
                  className="w-full rounded-lg border border-emerald-900/70 bg-[#050907] px-3 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-emerald-500"
                />
              </div>
            )}

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="fan@example.com"
                className="w-full rounded-lg border border-emerald-900/70 bg-[#050907] px-3 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-emerald-500"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={isSignup ? 'Minimum 6 characters' : 'Your password'}
                className="w-full rounded-lg border border-emerald-900/70 bg-[#050907] px-3 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-emerald-500"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl bg-gradient-to-r from-emerald-600 to-pitch-500 py-2.5 text-sm font-bold text-white shadow-md shadow-emerald-950 transition hover:from-emerald-500 hover:to-pitch-400 disabled:opacity-50"
            >
              {submitting
                ? isSignup
                  ? 'Creating account...'
                  : 'Signing in...'
                : isSignup
                ? 'Sign up'
                : 'Log in'}
            </button>
          </form>

          <div className="mt-5 text-center text-xs text-slate-400">
            {isSignup ? (
              <>
                Already have an account?{' '}
                <Link to="/login" className="font-semibold text-emerald-400 hover:underline">
                  Log in
                </Link>
              </>
            ) : (
              <>
                New to Krikbuzz Live?{' '}
                <Link to="/signup" className="font-semibold text-emerald-400 hover:underline">
                  Sign up
                </Link>
              </>
            )}
          </div>
        </div>
      </div>
    </main>
  );
};
