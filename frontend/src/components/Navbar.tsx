import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Activity, LogOut, Shield, User as UserIcon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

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
    <header className="sticky top-0 z-40 border-b border-obsidian-700/80 bg-obsidian-950/90 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-6">
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-pitch-500/15 ring-1 ring-pitch-500/35">
              <Activity className="h-4.5 w-4.5 text-pitch-400" />
            </div>
            <div className="flex items-baseline gap-1.5">
              <span className="font-display text-base font-bold tracking-tight text-white">
                Krikbuzz
              </span>
              <span className="rounded bg-pitch-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-pitch-400">
                Live
              </span>
            </div>
          </Link>

          <nav className="hidden items-center gap-1 md:flex">
            <Link
              to="/"
              className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                isActive('/')
                  ? 'bg-obsidian-800 text-white'
                  : 'text-slate-400 hover:text-white hover:bg-obsidian-850'
              }`}
            >
              Overview
            </Link>
            <Link
              to="/match/demo"
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                isActive('/match')
                  ? 'bg-obsidian-800 text-white'
                  : 'text-slate-400 hover:text-white hover:bg-obsidian-850'
              }`}
            >
              <span className="h-1.5 w-1.5 rounded-full bg-red-500 live-dot" />
              Match Centre
            </Link>
            {user && (
              <Link
                to="/profile"
                className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                  isActive('/profile')
                    ? 'bg-obsidian-800 text-white'
                    : 'text-slate-400 hover:text-white hover:bg-obsidian-850'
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
                className="flex items-center gap-2 rounded-lg border border-obsidian-700 bg-obsidian-900 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-obsidian-600 hover:bg-obsidian-850"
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
                className="inline-flex items-center justify-center rounded-lg border border-obsidian-700 bg-obsidian-900 p-2 text-slate-400 transition hover:border-obsidian-600 hover:text-white"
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
                className="rounded-lg bg-pitch-600 px-3.5 py-1.5 text-sm font-semibold text-white transition hover:bg-pitch-500"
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
