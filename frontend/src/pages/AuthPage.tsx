import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, AlertCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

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
    <main className="mx-auto flex min-h-[calc(100vh-56px)] max-w-md items-center px-4 py-12">
      <div className="broadcast-card-elevated w-full p-6 sm:p-8">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-pitch-500/15 ring-1 ring-pitch-500/35">
            <Activity className="h-4 w-4 text-pitch-400" />
          </div>
          <span className="font-display text-lg font-bold text-white">Krikbuzz Live</span>
        </div>

        <h1 className="mt-5 font-display text-2xl font-bold text-white">
          {isSignup ? 'Create your fan account' : 'Welcome back'}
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
                className="w-full rounded-lg border border-obsidian-700 bg-obsidian-950 px-3 py-2 text-sm text-white placeholder-slate-500 outline-none focus:border-pitch-500"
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
              className="w-full rounded-lg border border-obsidian-700 bg-obsidian-950 px-3 py-2 text-sm text-white placeholder-slate-500 outline-none focus:border-pitch-500"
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
              className="w-full rounded-lg border border-obsidian-700 bg-obsidian-950 px-3 py-2 text-sm text-white placeholder-slate-500 outline-none focus:border-pitch-500"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-pitch-600 py-2.5 text-sm font-semibold text-white transition hover:bg-pitch-500 disabled:opacity-50"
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
              <Link to="/login" className="font-semibold text-pitch-400 hover:underline">
                Log in
              </Link>
            </>
          ) : (
            <>
              New to Krikbuzz Live?{' '}
              <Link to="/signup" className="font-semibold text-pitch-400 hover:underline">
                Sign up
              </Link>
            </>
          )}
        </div>
      </div>
    </main>
  );
};
