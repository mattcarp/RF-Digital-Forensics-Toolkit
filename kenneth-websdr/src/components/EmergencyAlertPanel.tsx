"use client";

import React from 'react';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Activity, AlertTriangle, PhoneCall, LifeBuoy, Radio, Siren, Waves } from 'lucide-react';
import { Progress } from '@/components/ui/progress';

// Severity levels for maritime emergencies
export type MaritimeSeverity = 'MAYDAY' | 'PAN-PAN' | 'SECURITE' | 'INFO';

export interface EmergencyEvent {
  id: string;
  timestamp: number;
  type: MaritimeSeverity;
  frequencyMHz: number;
  description: string;
  audioLevel?: number; // 0-1 normalized
  acknowledged?: boolean;
}

interface EmergencyAlertPanelProps {
  channel16Monitoring: boolean;
  lastAudioLevel: number; // 0-1
  activeEvent?: EmergencyEvent | null;
  eventHistory: EmergencyEvent[];
  onAcknowledge?: (id: string) => void;
  onTune?: (freq: number) => void;
  onEscalate?: (event: EmergencyEvent) => void;
  monitoringStatus?: 'idle' | 'scanning' | 'alert' | 'error';
  dscActivity?: boolean;
}

const severityColors: Record<MaritimeSeverity, string> = {
  'MAYDAY': 'bg-red-600/20 text-red-400 border-red-500/50',
  'PAN-PAN': 'bg-orange-500/20 text-orange-400 border-orange-400/50',
  'SECURITE': 'bg-yellow-500/20 text-yellow-300 border-yellow-400/50',
  'INFO': 'bg-blue-500/20 text-blue-300 border-blue-400/50'
};

const severityShort: Record<MaritimeSeverity, string> = {
  'MAYDAY': 'MAYDAY',
  'PAN-PAN': 'PAN',
  'SECURITE': 'SEC',
  'INFO': 'INFO'
};

export function EmergencyAlertPanel({
  channel16Monitoring,
  lastAudioLevel,
  activeEvent,
  eventHistory,
  onAcknowledge,
  onTune,
  onEscalate,
  monitoringStatus = 'idle',
  dscActivity
}: EmergencyAlertPanelProps) {
  const statusBadge = () => {
    switch (monitoringStatus) {
      case 'scanning':
        return <Badge className="bg-blue-500/20 text-blue-400 border-blue-500/50 animate-pulse">Scanning</Badge>;
      case 'alert':
        return <Badge className="bg-red-600/20 text-red-400 border-red-500/50 animate-pulse">ALERT</Badge>;
      case 'error':
        return <Badge className="bg-red-800/30 text-red-500 border-red-700/50">Error</Badge>;
      default:
        return <Badge variant="outline" className="text-slate-300">Idle</Badge>;
    }
  };

  return (
    <Card className="bg-slate-900/50 border-slate-800" data-testid="emergency-alert-panel">
      <CardHeader className="pb-3 flex flex-row items-center justify-between space-y-0">
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <Siren className="h-4 w-4 text-red-400" />
          Maritime Emergency Monitor
        </CardTitle>
        {statusBadge()}
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Channel 16 Monitoring Status */}
        <div className="flex items-center justify-between p-2 rounded bg-slate-950 border border-slate-800">
          <div className="flex items-center gap-2">
            <Radio className={`h-4 w-4 ${channel16Monitoring ? 'text-green-400' : 'text-slate-500'}`} />
            <div>
              <div className="text-xs font-medium text-slate-200">Channel 16 (156.800 MHz)</div>
              <div className="text-[10px] text-slate-400 uppercase tracking-wide">Distress & Calling</div>
            </div>
          </div>
          <Badge className={channel16Monitoring ? 'bg-green-500/20 text-green-400 border-green-500/50' : 'bg-slate-700/50 text-slate-300 border-slate-600/50'}>
            {channel16Monitoring ? 'ACTIVE' : 'INACTIVE'}
          </Badge>
        </div>

        {/* Audio Level / VAD */}
        <div>
          <div className="flex items-center justify-between mb-1">
            <span className="text-xs text-slate-400">Voice Activity</span>
            <span className="text-[10px] text-slate-500 font-mono">{Math.round(lastAudioLevel * 100)}%</span>
          </div>
          <div className="h-2 rounded bg-slate-800 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-green-500 via-yellow-400 to-red-500 transition-all"
              style={{ width: `${Math.min(100, lastAudioLevel * 100)}%` }}
            />
          </div>
        </div>

        {/* DSC Activity */}
        <div className="flex items-center justify-between text-xs p-2 rounded border border-slate-800 bg-slate-950">
          <div className="flex items-center gap-2">
            <Waves className={`h-3 w-3 ${dscActivity ? 'text-blue-400 animate-pulse' : 'text-slate-500'}`} />
            <span className="text-slate-300">DSC CH70 Activity</span>
          </div>
          <Badge variant="outline" className={dscActivity ? 'border-blue-500/50 text-blue-400' : 'text-slate-400'}>
            {dscActivity ? 'BURSTS' : 'QUIET'}
          </Badge>
        </div>

        {/* Active Emergency Event */}
        {activeEvent && (
          <Alert className={`${severityColors[activeEvent.type]} border-2 relative`}>
            <AlertTriangle className="h-4 w-4" />
            <div className="flex flex-col w-full">
              <div className="flex items-center justify-between">
                <AlertTitle className="flex items-center gap-2">
                  <Badge className={`${severityColors[activeEvent.type]} px-1 py-0.5 text-[10px] font-bold`}>{severityShort[activeEvent.type]}</Badge>
                  {activeEvent.type} DETECTED
                </AlertTitle>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" className="h-7 text-xs" onClick={() => onTune?.(activeEvent.frequencyMHz)}>Tune</Button>
                  {!activeEvent.acknowledged && (
                    <Button size="sm" className="h-7 text-xs bg-red-600 hover:bg-red-700" onClick={() => onAcknowledge?.(activeEvent.id)}>Acknowledge</Button>
                  )}
                </div>
              </div>
              <AlertDescription className="mt-1 text-xs text-slate-200">
                {activeEvent.description}
              </AlertDescription>
              <div className="mt-2 flex items-center justify-between text-[10px] text-slate-400 font-mono">
                <span>{new Date(activeEvent.timestamp).toLocaleTimeString()}</span>
                <span>{activeEvent.frequencyMHz.toFixed(3)} MHz</span>
              </div>
            </div>
          </Alert>
        )}

        {/* Quick Tune Emergency Frequencies */}
        <div>
          <div className="text-[10px] font-medium text-slate-400 mb-2 uppercase tracking-wide">Emergency Quick Tune</div>
          <div className="grid grid-cols-3 gap-2">
            {[
              { label: 'CH16', freq: 156.8, type: 'Distress' },
              { label: 'CH70', freq: 156.525, type: 'DSC' },
              { label: 'SAR', freq: 156.3, type: 'Rescue' },
              { label: 'CG', freq: 156.7, type: 'Coast' },
              { label: 'AIS1', freq: 161.975, type: 'AIS' },
              { label: 'AIS2', freq: 162.025, type: 'AIS' }
            ].map(btn => (
              <Button
                key={btn.label}
                size="sm"
                variant="outline"
                className="h-8 text-[10px] flex flex-col items-center justify-center"
                onClick={() => onTune?.(btn.freq)}
              >
                <span className="font-bold">{btn.label}</span>
                <span className="text-[9px] text-slate-400">{btn.freq}</span>
              </Button>
            ))}
          </div>
        </div>

        {/* Event History */}
        <div>
          <div className="text-[10px] font-medium text-slate-400 mb-2 uppercase tracking-wide flex items-center gap-2">
            <Activity className="h-3 w-3" /> Recent Maritime Events
          </div>
          <div className="space-y-1 max-h-32 overflow-y-auto pr-1">
            {eventHistory.length === 0 && (
              <div className="text-[10px] text-slate-500 italic py-2 text-center">No events detected</div>
            )}
            {eventHistory.map(ev => (
              <div key={ev.id} className="flex items-center justify-between p-1.5 rounded bg-slate-950 border border-slate-800">
                <div className="flex items-center gap-2 min-w-0">
                  <Badge className={`${severityColors[ev.type]} px-1 py-0.5 text-[9px]`}>{severityShort[ev.type]}</Badge>
                  <div className="min-w-0">
                    <div className="text-[10px] text-slate-300 truncate">{ev.description}</div>
                    <div className="text-[9px] text-slate-500 font-mono">{new Date(ev.timestamp).toLocaleTimeString()} • {ev.frequencyMHz.toFixed(3)} MHz</div>
                  </div>
                </div>
                {!ev.acknowledged && (
                  <Button size="sm" variant="ghost" className="h-6 text-[10px] px-2" onClick={() => onAcknowledge?.(ev.id)}>
                    Ack
                  </Button>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Malta Emergency Info */}
        <div className="p-2 rounded bg-slate-950 border border-slate-800 text-[10px] text-slate-400 leading-relaxed">
          <div className="font-medium text-slate-300 mb-1 flex items-center gap-1">
            <LifeBuoy className="h-3 w-3 text-blue-400" /> Malta SAR & Coast Guard
          </div>
          <ul className="space-y-0.5">
            <li>Rescue Coordination Centre (RCC Malta): +356 2123 2937</li>
            <li>VHF Distress: CH16 (156.800 MHz)</li>
            <li>DSC Distress: CH70 (156.525 MHz)</li>
            <li>EPIRB/406 MHz monitoring integrated via Cospas-Sarsat</li>
          </ul>
        </div>
      </CardContent>
    </Card>
  );
}

export default EmergencyAlertPanel;
