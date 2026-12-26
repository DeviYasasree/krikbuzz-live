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
  let colorClass = 'bg-obsidian-800 text-slate-200 border-obsidian-700';
  if (isWicket || label === 'W') {
    colorClass = 'bg-red-500/20 text-red-300 border-red-500/40 font-semibold';
  } else if (runsBat === 6 || label === '6') {
    colorClass = 'bg-pitch-500/20 text-pitch-300 border-pitch-500/40 font-semibold';
  } else if (runsBat === 4 || label === '4') {
    colorClass = 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35 font-semibold';
  } else if (label.startsWith('Wd') || label.startsWith('Nb') || label === 'Lb' || label === 'B') {
    colorClass = 'bg-amber-500/15 text-amber-300 border-amber-500/30';
  } else if (label === '0') {
    colorClass = 'bg-obsidian-850 text-slate-400 border-obsidian-700/80';
  }

  const sizeClass =
    size === 'sm'
      ? 'min-w-[26px] h-[26px] px-1.5 text-[11px]'
      : 'min-w-[32px] h-[32px] px-2 text-xs';

  return (
    <span
      className={`inline-flex items-center justify-center rounded-full border font-mono tabular-nums ${sizeClass} ${colorClass}`}
    >
      {label}
    </span>
  );
};
