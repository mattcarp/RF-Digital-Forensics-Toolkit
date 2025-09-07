'use client';

import { useState } from 'react';
import { Radio, ChevronUp, ChevronDown } from 'lucide-react';

interface FrequencyControlProps {
  frequency: number;
  onFrequencyChange: (freq: number) => void;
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
    <div className="bg-gray-800 rounded-lg p-4">
      <div className="flex items-center gap-2 mb-4">
        <Radio className="w-5 h-5 text-blue-500" />
        <h3 className="font-semibold">Frequency Control</h3>
      </div>

      {/* Main frequency display */}
      <div className="bg-gray-900 rounded-lg p-4 mb-4">
        <div className="flex items-center justify-center gap-2">
          <input
            type="text"
            value={inputValue}
            onChange={handleInputChange}
            onBlur={handleInputBlur}
            onKeyPress={handleKeyPress}
            className="bg-transparent text-3xl font-mono text-center text-white outline-none w-32"
          />
          <span className="text-xl text-gray-400">MHz</span>
        </div>

        {/* Fine tuning buttons */}
        <div className="flex justify-center gap-2 mt-4">
          <button
            onClick={() => adjustFrequency(-1)}
            className="px-3 py-1 bg-gray-700 hover:bg-gray-600 rounded transition-colors"
          >
            -1 MHz
          </button>
          <button
            onClick={() => adjustFrequency(-0.1)}
            className="px-3 py-1 bg-gray-700 hover:bg-gray-600 rounded transition-colors"
          >
            -0.1
          </button>
          <button
            onClick={() => adjustFrequency(0.1)}
            className="px-3 py-1 bg-gray-700 hover:bg-gray-600 rounded transition-colors"
          >
            +0.1
          </button>
          <button
            onClick={() => adjustFrequency(1)}
            className="px-3 py-1 bg-gray-700 hover:bg-gray-600 rounded transition-colors"
          >
            +1 MHz
          </button>
        </div>
      </div>

      {/* Malta frequency presets */}
      <div>
        <h4 className="text-sm font-medium text-gray-400 mb-2">Malta Frequencies</h4>
        <div className="grid grid-cols-2 gap-2">
          {MALTA_FREQUENCIES.map((preset) => (
            <button
              key={preset.freq}
              onClick={() => {
                onFrequencyChange(preset.freq);
                setInputValue(preset.freq.toString());
              }}
              className={`px-3 py-2 rounded text-sm transition-colors ${
                Math.abs(frequency - preset.freq) < 0.01
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-700 hover:bg-gray-600 text-gray-300'
              }`}
            >
              <div className="font-medium">{preset.name}</div>
              <div className="text-xs opacity-75">{preset.freq} MHz</div>
              {preset.type === 'Emergency' && (
                <div className="text-xs text-red-400 mt-1">EMERGENCY</div>
              )}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
