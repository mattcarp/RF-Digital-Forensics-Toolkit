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

const MALTA_FREQUENCIES = [
  { freq: 103.7, name: 'Magic Malta', type: 'FM' },
  { freq: 91.0, name: 'Calypso Radio', type: 'FM' },
  { freq: 89.7, name: 'Radio Malta', type: 'FM' },
  { freq: 156.8, name: 'Marine CH16', type: 'Emergency' },
  { freq: 121.5, name: 'Aviation Guard', type: 'Emergency' },
  { freq: 156.525, name: 'DSC CH70', type: 'Digital' },
];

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

        {/* Malta frequency presets */}
        <div>
          <h4 className="text-xs text-slate-400 mb-2">Malta Mission Frequencies</h4>
          <div className="grid grid-cols-1 gap-1">
            {MALTA_FREQUENCIES.map((preset) => (
              <Button
                key={preset.freq}
                variant={Math.abs(frequency - preset.freq) < 0.01 ? "default" : "ghost"}
                size="sm"
                onClick={() => {
                  onFrequencyChange(preset.freq);
                  setInputValue(preset.freq.toString());
                }}
                className="h-auto p-2 justify-start"
              >
                <div className="text-left">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-medium">{preset.name}</span>
                    <Badge variant="outline" className="text-xs">
                      {preset.type}
                    </Badge>
                  </div>
                  <div className="text-xs text-slate-400">{preset.freq} MHz</div>
                </div>
              </Button>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
