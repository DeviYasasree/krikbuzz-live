import React from 'react';

export const CricketEmblem: React.FC<{ className?: string }> = ({ className = 'h-5 w-5' }) => (
  <svg
    viewBox="0 0 32 32"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
    aria-hidden="true"
  >
    {/* Three stumps */}
    <rect x="8" y="6" width="2.4" height="20" rx="1.2" fill="#E2E8F0" />
    <rect x="14.8" y="6" width="2.4" height="20" rx="1.2" fill="#E2E8F0" />
    <rect x="21.6" y="6" width="2.4" height="20" rx="1.2" fill="#E2E8F0" />
    {/* Bails */}
    <rect x="8" y="4.2" width="7.2" height="1.8" rx="0.9" fill="#F59E0B" />
    <rect x="16.8" y="4.2" width="7.2" height="1.8" rx="0.9" fill="#F59E0B" />
    {/* Red leather cricket ball */}
    <circle cx="22.5" cy="21.5" r="6.2" fill="#DC2626" stroke="#7F1D1D" strokeWidth="1" />
    <path
      d="M17.8 18.2C20.2 20.1 21.8 22.8 22.8 26.2"
      stroke="#FEF2F2"
      strokeWidth="1.2"
      strokeDasharray="1.8 1.5"
      strokeLinecap="round"
    />
  </svg>
);

export const TeamCrest: React.FC<{
  shortName: string;
  size?: 'sm' | 'md' | 'lg';
}> = ({ shortName, size = 'md' }) => {
  const code = shortName.toUpperCase();
  const isMum = code === 'MUM';
  const isBlr = code === 'BLR';

  const palette = isMum
    ? 'from-blue-600/90 to-indigo-900 border-blue-400/50 text-blue-50'
    : isBlr
    ? 'from-red-600/90 to-rose-950 border-amber-400/50 text-amber-50'
    : 'from-emerald-600/90 to-emerald-950 border-emerald-400/50 text-emerald-50';

  const dims =
    size === 'sm'
      ? 'h-8 w-8 text-[10px] rounded-lg'
      : size === 'lg'
      ? 'h-12 w-12 text-xs rounded-xl'
      : 'h-10 w-10 text-[11px] rounded-xl';

  return (
    <div
      className={`inline-flex shrink-0 items-center justify-center border bg-gradient-to-br font-display font-extrabold tracking-wider shadow-lg shadow-black/40 ${palette} ${dims}`}
    >
      {code.slice(0, 3)}
    </div>
  );
};
