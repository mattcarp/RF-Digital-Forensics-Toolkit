'use client';

import { useState } from 'react';
import { Radio, ChevronUp, ChevronDown, Antenna } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

interface FrequencyControlProps {
  frequency: number;
  onFrequencyChange: (freq: number) => void;
  antenna?: string;
  onAntennaChange?: (antenna: string) => void;
  min?: number;
  max?: number;
  step?: number;
}

interface MaltaFrequencyPreset {
  freq: number;
  name: string;
  type: string; // Category label
  priority?: number; // Lower number = higher priority (e.g. 1 = distress)
  role?: string; // Additional descriptive role
}

const MALTA_FREQUENCIES: MaltaFrequencyPreset[] = [
  // Emergency / Distress
  { freq: 156.8, name: 'Channel 16', type: 'Distress', priority: 1, role: 'International Distress & Calling' },
  { freq: 156.525, name: 'Channel 70 (DSC)', type: 'DSC', priority: 2, role: 'Digital Selective Calling Distress' },
  { freq: 156.3, name: 'SAR Ops', type: 'SAR', priority: 3, role: 'Search & Rescue Operations' },
  { freq: 156.7, name: 'Coast Guard', type: 'Coast', priority: 4, role: 'Malta Coast Guard Ops' },
  // AIS
  { freq: 161.975, name: 'AIS 1', type: 'AIS', priority: 5, role: 'Ship Tracking Primary' },
  { freq: 162.025, name: 'AIS 2', type: 'AIS', priority: 6, role: 'Ship Tracking Secondary' },
  // Port / Harbour
  { freq: 156.75, name: 'Grand Harbour VTS', type: 'Port', priority: 7, role: 'Vessel Traffic Service' },
  { freq: 156.85, name: 'Ferry Ops', type: 'Port', priority: 8, role: 'Local Ferry Coordination' },
  { freq: 156.6, name: 'Port Services', type: 'Port', priority: 9, role: 'Support & Logistics' },
  // Working / Shipping Lanes
  { freq: 156.4, name: 'Working Ch 08', type: 'Working', priority: 10, role: 'Port / Ship Ops' },
  { freq: 156.625, name: 'Working Ch 72', type: 'Working', priority: 11, role: 'Ship-to-Ship' },
  // Aviation Guard for completeness
  { freq: 121.5, name: 'Aviation Guard', type: 'Aviation', priority: 12, role: 'International Aviation Emergency' },
  // Local FM (kept for mission context)
  { freq: 103.7, name: 'Magic Malta', type: 'FM', priority: 50 },
  { freq: 91.0, name: 'Calypso Radio', type: 'FM', priority: 51 },
  { freq: 89.7, name: 'Radio Malta', type: 'FM', priority: 52 },
];

const typeStyleMap: Record<string, string> = {
  'Distress': 'bg-red-600/20 text-red-400 border-red-500/40',
  'DSC': 'bg-blue-600/20 text-blue-300 border-blue-500/40',
  'SAR': 'bg-orange-600/20 text-orange-300 border-orange-500/40',
  'Coast': 'bg-green-600/20 text-green-300 border-green-500/40',
  'AIS': 'bg-purple-600/20 text-purple-300 border-purple-500/40',
  'Port': 'bg-yellow-600/20 text-yellow-300 border-yellow-500/40',
  'Working': 'bg-cyan-600/20 text-cyan-300 border-cyan-500/40',
  'Aviation': 'bg-indigo-600/20 text-indigo-300 border-indigo-500/40',
  'FM': 'bg-slate-700/30 text-slate-300 border-slate-600/40'
};

export default function FrequencyControl({
  frequency,
  onFrequencyChange,
  antenna,
  onAntennaChange,
  min = 1,
  max = 6000,
  step = 0.1
}: FrequencyControlProps) {
  const [inputValue, setInputValue] = useState(frequency.toString());

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setInputValue(e.target.value);
  };

  const handleInputBlur = () => {
    const freq = parseFloat(inputValue);
    if (!isNaN(freq) && freq >= min && freq <= max) {
      onFrequencyChange(freq);
    } else {
      setInputValue(frequency.toString());
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleInputBlur();
    }
  };

  const adjustFrequency = (delta: number) => {
    const newFreq = Math.min(max, Math.max(min, frequency + delta));
    onFrequencyChange(newFreq);
    setInputValue(newFreq.toString());
  };

  return (
    <Card className="bg-slate-900/50 border-slate-800" data-testid="frequency-control">
      <CardHeader className="pb-3">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <Radio className="h-4 w-4" />
          Frequency Control
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Main frequency display */}
        <div className="bg-slate-950 rounded-lg p-4">
          <div className="flex items-center justify-center gap-2">
            <Input
              type="text"
              value={inputValue}
              onChange={handleInputChange}
              onBlur={handleInputBlur}
              onKeyDown={handleKeyPress}
              className="bg-transparent text-2xl font-mono text-center text-white outline-none border-none w-28 p-0"
            />
            <span className="text-lg text-slate-400">MHz</span>
          </div>

          {/* Fine tuning buttons */}
          <div className="flex justify-center gap-1 mt-3">
            <Button
              size="sm"
              variant="outline"
              onClick={() => adjustFrequency(-1)}
              className="h-7 px-2 text-xs bg-slate-800 border-slate-700"
            >
              -1
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => adjustFrequency(-0.1)}
              className="h-7 px-2 text-xs bg-slate-800 border-slate-700"
            >
              -0.1
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => adjustFrequency(0.1)}
              className="h-7 px-2 text-xs bg-slate-800 border-slate-700"
            >
              +0.1
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => adjustFrequency(1)}
              className="h-7 px-2 text-xs bg-slate-800 border-slate-700"
            >
              +1
            </Button>
          </div>
        </div>

        {/* Antenna Selection */}
        {onAntennaChange && (
          <div>
            <h4 className="text-xs text-slate-400 mb-2 flex items-center gap-2">
              <Antenna className="h-3 w-3" />
              SDRplay Antenna Input
            </h4>
            <Select value={antenna || 'A'} onValueChange={onAntennaChange}>
              <SelectTrigger className="bg-slate-950 border-slate-800 text-white">
                <SelectValue placeholder="Select antenna" />
              </SelectTrigger>
              <SelectContent className="bg-slate-950 border-slate-800">
                <SelectItem value="A" className="text-white hover:bg-slate-800">
                  <div className="flex items-center justify-between w-full">
                    <span>Antenna A</span>
                    <Badge variant="outline" className="ml-2 text-xs">Primary</Badge>
                  </div>
                </SelectItem>
                <SelectItem value="B" className="text-white hover:bg-slate-800">
                  <div className="flex items-center justify-between w-full">
                    <span>Antenna B</span>
                    <Badge variant="outline" className="ml-2 text-xs">Secondary</Badge>
                  </div>
                </SelectItem>
                <SelectItem value="C" className="text-white hover:bg-slate-800">
                  <div className="flex items-center justify-between w-full">
                    <span>Antenna C</span>
                    <Badge variant="outline" className="ml-2 text-xs">Auxiliary</Badge>
                  </div>
                </SelectItem>
              </SelectContent>
            </Select>
          </div>
        )}

        {/* Malta frequency presets (priority sorted) */}
        <div>
          <h4 className="text-xs text-slate-400 mb-2 flex items-center justify-between">
            <span>Malta Maritime & Mission Frequencies</span>
            <Badge variant="outline" className="text-[9px]">{MALTA_FREQUENCIES.length}</Badge>
          </h4>
          <div className="grid grid-cols-1 gap-1">
            {MALTA_FREQUENCIES.sort((a,b) => (a.priority || 999) - (b.priority || 999)).map((preset) => {
              const selected = Math.abs(frequency - preset.freq) < 0.005;
              return (
                <Button
                  key={preset.freq}
                  variant={selected ? "default" : "ghost"}
                  size="sm"
                  onClick={() => {
                    onFrequencyChange(preset.freq);
                    setInputValue(preset.freq.toString());
                  }}
                  className={`h-auto p-2 justify-start relative group ${selected ? '' : 'hover:bg-slate-800/50'}`}
                >
                  <div className="flex flex-col items-start gap-0.5 w-full">
                    <div className="flex items-center gap-2 w-full">
                      <span className="text-[11px] font-medium tracking-tight">{preset.name}</span>
                      <Badge
                        variant="outline"
                        className={`text-[10px] px-1 py-0.5 font-mono ${typeStyleMap[preset.type] || ''}`}
                      >
                        {preset.type}
                      </Badge>
                      {preset.priority && preset.priority <= 4 && (
                        <span className="text-[9px] text-red-400 font-bold animate-pulse">PRIORITY</span>
                      )}
                    </div>
                    <div className="w-full flex items-center justify-between">
                      <div className="text-[10px] text-slate-400 font-mono">{preset.freq.toFixed(3)} MHz</div>
                      {preset.role && (
                        <div className="text-[9px] text-slate-500 truncate max-w-[120px] text-right">{preset.role}</div>
                      )}
                    </div>
                  </div>
                </Button>
              );
            })}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
