"use client";

import React from 'react';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Radio, Waves, LifeBuoy, Anchor, Satellite, Shield } from 'lucide-react';

interface MaritimeFrequencyPresetsProps {
  currentFrequency: number;
  onTune: (freq: number) => void;
  onOptimizedTune?: (freq: number, options?: { gain?: number; antenna?: string }) => void;
  className?: string;
  activityMap?: Record<string, number>; // frequencyMHz -> activity level 0-1
}

interface MaritimeFrequencyGroup {
  id: string;
  title: string;
  icon: React.ReactNode;
  description: string;
  frequencies: {
    label: string;
    freq: number;
    role: string;
    priority?: number; // lower = higher priority
    type: 'distress' | 'dsc' | 'sar' | 'coast' | 'ais' | 'shipping' | 'port' | 'other';
  }[];
}

const GROUPS: MaritimeFrequencyGroup[] = [
  {
    id: 'emergency',
    title: 'Emergency & Distress',
    icon: <LifeBuoy className="h-3 w-3" />,
    description: 'International emergency and distress frequencies',
    frequencies: [
      { label: 'Channel 16', freq: 156.8, role: 'Distress & Calling', priority: 1, type: 'distress' },
      { label: 'Channel 70', freq: 156.525, role: 'DSC Distress Digital', priority: 2, type: 'dsc' },
      { label: '121.500 MHz', freq: 121.5, role: 'Aviation Emergency Guard', priority: 5, type: 'other' }
    ]
  },
  {
    id: 'malta-coast',
    title: 'Malta Coast Guard & SAR',
    icon: <Shield className="h-3 w-3" />,
    description: 'National coordination & rescue operations',
    frequencies: [
      { label: 'SAR', freq: 156.3, role: 'Search & Rescue Ops', priority: 3, type: 'sar' },
      { label: 'Coast Guard', freq: 156.7, role: 'Malta Coast Guard Operations', priority: 4, type: 'coast' }
    ]
  },
  {
    id: 'ais',
    title: 'AIS Ship Tracking',
    icon: <Satellite className="h-3 w-3" />,
    description: 'Automatic Identification System channels',
    frequencies: [
      { label: 'AIS 1', freq: 161.975, role: 'Primary AIS Data', priority: 6, type: 'ais' },
      { label: 'AIS 2', freq: 162.025, role: 'Secondary AIS Data', priority: 7, type: 'ais' }
    ]
  },
  {
    id: 'ports',
    title: 'Port & Harbour Operations',
    icon: <Anchor className="h-3 w-3" />,
    description: 'Grand Harbour & Valletta traffic',
    frequencies: [
      { label: 'Grand Harbour VTS', freq: 156.75, role: 'Vessel Traffic Service', priority: 8, type: 'port' },
      { label: 'Ferry Ops', freq: 156.85, role: 'Local Ferry Coordination', priority: 11, type: 'port' },
      { label: 'Port Services', freq: 156.6, role: 'Support & Services', priority: 12, type: 'port' }
    ]
  },
  {
    id: 'shipping',
    title: 'Mediterranean Shipping Lanes',
    icon: <Waves className="h-3 w-3" />,
    description: 'High traffic maritime corridors',
    frequencies: [
      { label: 'Working CH 06', freq: 156.3, role: 'SAR / Working', priority: 9, type: 'shipping' },
      { label: 'Working CH 08', freq: 156.4, role: 'Port Ops', priority: 10, type: 'shipping' },
      { label: 'Working CH 72', freq: 156.625, role: 'Ship-to-Ship', priority: 13, type: 'shipping' }
    ]
  }
];

const typeStyles: Record<string, string> = {
  distress: 'bg-red-600/20 text-red-400 border-red-500/40',
  dsc: 'bg-blue-600/20 text-blue-300 border-blue-500/40',
  sar: 'bg-orange-600/20 text-orange-300 border-orange-500/40',
  coast: 'bg-green-600/20 text-green-300 border-green-500/40',
  ais: 'bg-purple-600/20 text-purple-300 border-purple-500/40',
  shipping: 'bg-cyan-600/20 text-cyan-300 border-cyan-500/40',
  port: 'bg-yellow-600/20 text-yellow-300 border-yellow-500/40',
  other: 'bg-slate-600/20 text-slate-300 border-slate-500/40'
};

export function MaritimeFrequencyPresets({ currentFrequency, onTune, onOptimizedTune, className = '', activityMap = {} }: MaritimeFrequencyPresetsProps) {
  const renderFrequencyButton = (f: MaritimeFrequencyGroup['frequencies'][number]) => {
    const selected = Math.abs(currentFrequency - f.freq) < 0.003;
    const activity = activityMap[f.freq.toFixed(3)] || 0; // 0-1
    return (
      <Button
        key={f.freq}
        variant={selected ? 'default' : 'ghost'}
        size="sm"
        onClick={() => {
          if (onOptimizedTune) {
            onOptimizedTune(f.freq);
          } else {
            onTune(f.freq);
          }
        }}
        className={`h-auto py-2 px-2 justify-start flex flex-col items-start gap-1 relative group ${selected ? '' : 'hover:bg-slate-800/60'}`}
      >
        <div className="flex items-center gap-2 w-full">
          <Badge className={`text-[9px] px-1 py-0.5 ${typeStyles[f.type]} font-mono tracking-tight`}>{f.label}</Badge>
          {f.priority && f.priority <= 4 && (
            <span className="text-[9px] text-red-400 font-bold animate-pulse">PRIORITY</span>
          )}
          {activity > 0.4 && (
            <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
          )}
        </div>
        <div className="text-[10px] text-slate-300 font-mono">{f.freq.toFixed(3)} MHz</div>
        <div className="text-[9px] text-slate-500 truncate w-full">{f.role}</div>
        {activity > 0 && (
          <div className="w-full h-1 bg-slate-800 rounded overflow-hidden mt-1">
            <div className="h-full bg-gradient-to-r from-green-500 via-yellow-400 to-red-500" style={{ width: `${Math.min(100, activity * 100)}%` }} />
          </div>
        )}
      </Button>
    );
  };

  return (
    <Card className={`bg-slate-900/50 border-slate-800 ${className}`} data-testid="maritime-frequency-presets">
      <CardHeader className="pb-3">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <Radio className="h-4 w-4" /> Malta Maritime Frequencies
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {GROUPS.map(group => (
          <div key={group.id} className="border border-slate-800 rounded-lg bg-slate-950/40">
            <div className="flex items-center justify-between p-2 border-b border-slate-800 bg-slate-950/60">
              <div className="flex items-center gap-2">
                {group.icon}
                <div>
                  <div className="text-[11px] font-semibold text-slate-200 tracking-wide uppercase">{group.title}</div>
                  <div className="text-[10px] text-slate-500">{group.description}</div>
                </div>
              </div>
              <Badge variant="outline" className="text-[9px]">{group.frequencies.length}</Badge>
            </div>
            <div className="grid grid-cols-1 gap-1 p-2">
              {group.frequencies.sort((a,b) => (a.priority||99) - (b.priority||99)).map(renderFrequencyButton)}
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

export default MaritimeFrequencyPresets;
