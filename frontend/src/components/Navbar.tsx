import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut, Shield, User as UserIcon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { CricketEmblem } from './CricketIcons';

export const Navbar: React.FC = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const isActive = (path: string) =>
    path === '/' ? location.pathname === '/' : location.pathname.startsWith(path);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <header className="sticky top-0 z-40 border-b border-emerald-900/60 bg-[#060a08]/92 backdrop-blur-md">
      <div className="mx-auto flex h-15 max-w-7xl items-center justify-between px-4 py-2.5 sm:px-6">
        <div className="flex items-center gap-6">
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-950 to-obsidian-900 ring-1 ring-emerald-500/35 shadow-inner transition group-hover:ring-emerald-400/60">
              <CricketEmblem className="h-6 w-6" />
            </div>
            <div className="flex items-baseline gap-1.5">
              <span className="font-display text-lg font-extrabold tracking-tight text-white">
                Krikbuzz
              </span>
              <span className="inline-flex items-center gap-1 rounded bg-red-600/20 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-red-400 ring-1 ring-inset ring-red-500/30">
                <span className="h-1.5 w-1.5 rounded-full bg-red-500 live-dot" />
                Live
              </span>
            </div>
          </Link>

          <nav className="hidden items-center gap-1 md:flex">
            <Link
              to="/"
              className={`rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                isActive('/')
                  ? 'bg-emerald-950/80 text-white ring-1 ring-inset ring-emerald-700/50'
                  : 'text-slate-300 hover:text-white hover:bg-emerald-950/40'
              }`}
            >
              Stadium
            </Link>
            <Link
              to="/match/demo"
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                isActive('/match')
                  ? 'bg-emerald-950/80 text-white ring-1 ring-inset ring-emerald-700/50'
                  : 'text-slate-300 hover:text-white hover:bg-emerald-950/40'
              }`}
            >
              <span className="h-1.5 w-1.5 rounded-full bg-red-500 live-dot" />
              Match Centre
            </Link>
            {user && (
              <Link
                to="/profile"
                className={`rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                  isActive('/profile')
                    ? 'bg-emerald-950/80 text-white ring-1 ring-inset ring-emerald-700/50'
                    : 'text-slate-300 hover:text-white hover:bg-emerald-950/40'
                }`}
              >
                Profile
              </Link>
            )}
          </nav>
        </div>

        <div className="flex items-center gap-2.5">
          {user ? (
            <>
              <Link
                to="/profile"
                className="flex items-center gap-2 rounded-lg border border-emerald-900/70 bg-[#0b1310] px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-emerald-600/60 hover:bg-emerald-950/60"
              >
                {user.role === 'admin' ? (
                  <Shield className="h-3.5 w-3.5 text-amber-400" />
                ) : (
                  <UserIcon className="h-3.5 w-3.5 text-pitch-400" />
                )}
                <span className="max-w-[120px] truncate">{user.name}</span>
                {user.role === 'admin' && (
                  <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-amber-300">
                    Admin
                  </span>
                )}
              </Link>
              <button
                onClick={handleLogout}
                title="Log out"
                className="inline-flex items-center justify-center rounded-lg border border-emerald-900/70 bg-[#0b1310] p-2 text-slate-400 transition hover:border-emerald-600/60 hover:text-white"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-300 transition hover:text-white"
              >
                Log in
              </Link>
              <Link
                to="/signup"
                className="rounded-lg bg-gradient-to-r from-emerald-600 to-pitch-500 px-3.5 py-1.5 text-sm font-semibold text-white shadow-sm shadow-emerald-950 transition hover:from-emerald-500 hover:to-pitch-400"
              >
                Sign up
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
};
