import React from 'react';

interface BallChipProps {
  label: string;
  isWicket?: boolean;
  runsBat?: number;
  size?: 'sm' | 'md';
}

export const BallChip: React.FC<BallChipProps> = ({
  label,
  isWicket = false,
  runsBat = 0,
  size = 'md',
}) => {
  let colorClass = 'bg-black/40 text-slate-200 border-emerald-900/70';
  if (isWicket || label === 'W') {
    colorClass =
      'bg-gradient-to-br from-red-600 to-red-900 text-white border-red-400/70 font-bold shadow-sm shadow-red-950';
  } else if (runsBat === 6 || label === '6') {
    colorClass =
      'bg-gradient-to-br from-amber-500/30 to-emerald-600/30 text-amber-200 border-amber-400/60 font-bold';
  } else if (runsBat === 4 || label === '4') {
    colorClass =
      'bg-emerald-500/25 text-emerald-200 border-emerald-400/55 font-bold';
  } else if (label.startsWith('Wd') || label.startsWith('Nb') || label === 'Lb' || label === 'B') {
    colorClass = 'bg-amber-500/15 text-amber-300 border-amber-500/40 font-semibold';
  } else if (label === '0') {
    colorClass = 'bg-[#080d0b] text-slate-400 border-emerald-950/90';
  }

  const sizeClass =
    size === 'sm'
      ? 'min-w-[28px] h-[28px] px-1.5 text-[11px]'
      : 'min-w-[34px] h-[34px] px-2 text-xs';

  return (
    <span
      className={`inline-flex items-center justify-center rounded-full border font-mono tabular-nums ${sizeClass} ${colorClass}`}
    >
      {label}
    </span>
  );
};
