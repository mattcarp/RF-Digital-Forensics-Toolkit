"use client";

import { useCallback, useEffect, useRef, useState } from 'react';
import { toast } from '@/hooks/use-toast';
import type { EmergencyEvent, MaritimeSeverity } from '@/components/EmergencyAlertPanel';

interface MaritimeMonitoringOptions {
  pollingIntervalMs?: number;
  backendUrl?: string; // e.g. http://localhost:8000/maritime
  simulate?: boolean;
}

interface UseMaritimeMonitoringReturn {
  channel16Monitoring: boolean;
  lastAudioLevel: number; // 0-1
  activeEvent: EmergencyEvent | null;
  eventHistory: EmergencyEvent[];
  monitoringStatus: 'idle' | 'scanning' | 'alert' | 'error';
  dscActivity: boolean;
  activityMap: Record<string, number>; // frequency -> activity 0-1
  startMonitoring: () => void;
  stopMonitoring: () => void;
  acknowledgeEvent: (id: string) => void;
  tuneEmergency: (freq: number) => void;
  simulateEvent: (severity: MaritimeSeverity) => void;
}

// Helper to create an emergency event
function createEvent(type: MaritimeSeverity, description: string, frequencyMHz: number): EmergencyEvent {
  return {
    id: `${Date.now()}-${Math.random().toString(36).slice(2,8)}`,
    timestamp: Date.now(),
    type,
    frequencyMHz,
    description,
    audioLevel: Math.random(),
    acknowledged: false
  };
}

export function useMaritimeMonitoring(options: MaritimeMonitoringOptions = {}): UseMaritimeMonitoringReturn {
  const { pollingIntervalMs = 2500, backendUrl = 'http://localhost:8000/maritime', simulate = true } = options;
  const [channel16Monitoring, setChannel16Monitoring] = useState(true);
  const [lastAudioLevel, setLastAudioLevel] = useState(0);
  const [activeEvent, setActiveEvent] = useState<EmergencyEvent | null>(null);
  const [eventHistory, setEventHistory] = useState<EmergencyEvent[]>([]);
  const [monitoringStatus, setMonitoringStatus] = useState<'idle' | 'scanning' | 'alert' | 'error'>('idle');
  const [dscActivity, setDscActivity] = useState(false);
  const [activityMap, setActivityMap] = useState<Record<string, number>>({});
  const monitoringRef = useRef(false);
  const lastPollRef = useRef<number>(0);

  // Frequencies of interest for activity mapping
  const watchFrequencies = [156.8, 156.525, 156.3, 156.7, 161.975, 162.025, 121.5];

  const updateActivityMap = useCallback(() => {
    setActivityMap(prev => {
      const newMap: Record<string, number> = { ...prev };
      watchFrequencies.forEach(f => {
        // Decay existing activity
        const key = f.toFixed(3);
        const existing = newMap[key] || 0;
        let next = existing * 0.85; // decay
        // Random chance of new activity bursts, higher for Ch16 and DSC
        const baseChance = f === 156.8 ? 0.5 : f === 156.525 ? 0.25 : 0.15;
        if (Math.random() < baseChance) {
          next = Math.min(1, next + Math.random() * 0.6);
        }
        newMap[key] = next;
      });
      return newMap;
    });
  }, [watchFrequencies]);

  const generateSimulatedEvent = useCallback(() => {
    // Weighted probabilities for different severities
    const roll = Math.random();
    if (roll > 0.985) {
      const sevRoll = Math.random();
      let type: MaritimeSeverity = 'INFO';
      if (sevRoll > 0.92) type = 'MAYDAY';
      else if (sevRoll > 0.8) type = 'PAN-PAN';
      else if (sevRoll > 0.6) type = 'SECURITE';

      let freq = 156.8; // default CH16
      if (type === 'SECURITE') freq = 156.525; // DSC or announcement origin
      if (type === 'PAN-PAN') freq = 156.3; // SAR working

      const descriptions: Record<MaritimeSeverity, string[]> = {
        'MAYDAY': [
          'MAYDAY MAYDAY MAYDAY – Distress call detected with weak voice',
          'Distress signal: possible vessel taking on water',
          'Emergency beacon relay – immediate assistance requested'
        ],
        'PAN-PAN': [
          'PAN-PAN – Vessel experiencing mechanical issues near harbour',
          'Urgency call: medical assistance requested',
          'Navigation hazard report broadcast'
        ],
        'SECURITE': [
          'SECURITE – Weather warning for coastal waters',
          'SECURITE – Navigation advisory broadcast',
          'Coast Guard safety broadcast'
        ],
        'INFO': [
          'Routine channel 16 call detected',
          'General ship-to-ship communication',
          'Harbour traffic check-in'
        ]
      };

      const descriptionList = descriptions[type];
      const description = descriptionList[Math.floor(Math.random() * descriptionList.length)];
      return createEvent(type, description, freq);
    }
    return null;
  }, []);

  const pollBackend = useCallback(async () => {
    if (!monitoringRef.current) return;
    try {
      // Simulated polling logic – in real integration, fetch from backendUrl
      if (simulate) {
        updateActivityMap();
        setLastAudioLevel(Math.random());
        setDscActivity(Math.random() > 0.85);

        const newEvent = generateSimulatedEvent();
        if (newEvent) {
          setActiveEvent(newEvent);
          setEventHistory(prev => [newEvent, ...prev].slice(0, 100));
          setMonitoringStatus('alert');
          toast({
            title: `${newEvent.type} Detected`,
            description: newEvent.description,
          });
        } else if (!activeEvent) {
          setMonitoringStatus('scanning');
        }
      } else {
        const resp = await fetch(`${backendUrl}/status`);
        if (resp.ok) {
          const data = await resp.json();
          // Map backend fields (assumed schema – adjust when real backend known)
          setLastAudioLevel(data.audio_level ?? Math.random());
          setDscActivity(data.dsc_activity ?? false);
          setMonitoringStatus(data.active_alert ? 'alert' : 'scanning');
          if (data.active_alert && (!activeEvent || activeEvent.id !== data.active_alert.id)) {
            const event: EmergencyEvent = {
              id: data.active_alert.id,
              timestamp: Date.now(),
              type: data.active_alert.type,
              frequencyMHz: data.active_alert.frequencyMHz,
              description: data.active_alert.description,
              audioLevel: data.active_alert.audioLevel,
              acknowledged: data.active_alert.acknowledged
            };
            setActiveEvent(event);
            setEventHistory(prev => [event, ...prev]);
            toast({ title: `${event.type} Detected`, description: event.description });
          }
        }
      }
    } catch (err) {
      console.error('Maritime monitoring error', err);
      setMonitoringStatus('error');
    }
  }, [simulate, updateActivityMap, generateSimulatedEvent, backendUrl, activeEvent]);

  const startMonitoring = useCallback(() => {
    if (monitoringRef.current) return;
    monitoringRef.current = true;
    setMonitoringStatus('scanning');
    lastPollRef.current = performance.now();
  }, []);

  const stopMonitoring = useCallback(() => {
    monitoringRef.current = false;
    setMonitoringStatus('idle');
  }, []);

  const acknowledgeEvent = useCallback((id: string) => {
    setEventHistory(prev => prev.map(ev => ev.id === id ? { ...ev, acknowledged: true } : ev));
    if (activeEvent && activeEvent.id === id) {
      setActiveEvent({ ...activeEvent, acknowledged: true });
      setMonitoringStatus('scanning');
    }
  }, [activeEvent]);

  const tuneEmergency = useCallback((freq: number) => {
    // Placeholder for integration hook into parent frequency control
    console.log('Tune emergency frequency request', freq);
  }, []);

  const simulateEvent = useCallback((severity: MaritimeSeverity) => {
    const event = createEvent(severity, `${severity} manual simulation trigger`, severity === 'MAYDAY' ? 156.8 : severity === 'PAN-PAN' ? 156.3 : severity === 'SECURITE' ? 156.525 : 156.8);
    setActiveEvent(event);
    setEventHistory(prev => [event, ...prev]);
    setMonitoringStatus('alert');
    toast({ title: `${event.type} (Simulated)`, description: event.description });
  }, []);

  // Polling interval effect
  useEffect(() => {
    startMonitoring();
    const id = setInterval(pollBackend, pollingIntervalMs);
    return () => clearInterval(id);
  }, [pollBackend, pollingIntervalMs, startMonitoring]);

  // Auto-clear active event after some time if only INFO
  useEffect(() => {
    if (activeEvent && activeEvent.type === 'INFO') {
      const timeout = setTimeout(() => {
        setActiveEvent(null);
        setMonitoringStatus('scanning');
      }, 15000);
      return () => clearTimeout(timeout);
    }
  }, [activeEvent]);

  return {
    channel16Monitoring,
    lastAudioLevel,
    activeEvent,
    eventHistory,
    monitoringStatus,
    dscActivity,
    activityMap,
    startMonitoring,
    stopMonitoring,
    acknowledgeEvent,
    tuneEmergency,
    simulateEvent
  };
}

export default useMaritimeMonitoring;
