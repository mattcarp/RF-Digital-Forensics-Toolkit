'use client';

import { AlertTriangle, Activity, Radio } from 'lucide-react';

interface Signal {
  id: string;
  frequency: number;
  power: number;
  type: string;
  timestamp: string;
  distressLevel?: number;
  threatLevel?: number;
}

interface SignalListProps {
  signals?: Signal[];
}

export default function SignalList({ signals = [] }: SignalListProps) {
  const sortedSignals = [...signals].sort((a, b) => {
    // Sort by threat/distress level first, then by power
    const aUrgency = (a.threatLevel || 0) + (a.distressLevel || 0);
    const bUrgency = (b.threatLevel || 0) + (b.distressLevel || 0);
    if (aUrgency !== bUrgency) return bUrgency - aUrgency;
    return b.power - a.power;
  });

  const getSignalColor = (signal: Signal) => {
    if ((signal.threatLevel || 0) > 5) return 'text-red-500';
    if ((signal.distressLevel || 0) > 5) return 'text-blue-500';
    if (signal.power > -60) return 'text-green-500';
    if (signal.power > -80) return 'text-yellow-500';
    return 'text-gray-500';
  };

  const getSignalIcon = (signal: Signal) => {
    if ((signal.threatLevel || 0) > 5) return <AlertTriangle className="w-4 h-4 text-red-500" />;
    if ((signal.distressLevel || 0) > 5) return <AlertTriangle className="w-4 h-4 text-blue-500" />;
    return <Activity className="w-4 h-4 text-green-500" />;
  };

  return (
    <div className="bg-gray-900 rounded-lg border border-gray-800">
      <div className="p-4 border-b border-gray-800">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold flex items-center gap-2">
            <Radio className="w-5 h-5 text-blue-500" />
            Active Signals
          </h3>
          <span className="text-sm text-gray-400">{signals.length} detected</span>
        </div>
      </div>

      <div className="max-h-96 overflow-y-auto">
        {sortedSignals.length === 0 ? (
          <div className="p-8 text-center text-gray-500">
            <Activity className="w-12 h-12 mx-auto mb-3 opacity-50" />
            <p>No signals detected</p>
            <p className="text-sm mt-1">Start scanning to detect signals</p>
          </div>
        ) : (
          <div className="divide-y divide-gray-800">
            {sortedSignals.map((signal) => (
              <div
                key={signal.id}
                className="p-3 hover:bg-gray-800/50 transition-colors"
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-3">
                    {getSignalIcon(signal)}
                    <div>
                      <div className="font-medium text-white">
                        {signal.frequency.toFixed(1)} MHz
                      </div>
                      <div className="text-sm text-gray-400 mt-1">
                        Power: {signal.power.toFixed(1)} dBm
                      </div>
                      {signal.type && signal.type !== 'unknown' && (
                        <div className="text-xs text-gray-500 mt-1">
                          Type: {signal.type}
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="text-right">
                    {((signal.threatLevel || 0) > 0 || (signal.distressLevel || 0) > 0) && (
                      <div className="space-y-1">
                        {(signal.threatLevel || 0) > 0 && (
                          <div className="text-xs px-2 py-1 bg-red-900/30 text-red-400 rounded">
                            Threat: {signal.threatLevel}/10
                          </div>
                        )}
                        {(signal.distressLevel || 0) > 0 && (
                          <div className="text-xs px-2 py-1 bg-blue-900/30 text-blue-400 rounded">
                            Distress: {signal.distressLevel}/10
                          </div>
                        )}
                      </div>
                    )}
                    <div className="text-xs text-gray-500 mt-2">
                      {new Date(signal.timestamp).toLocaleTimeString()}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
