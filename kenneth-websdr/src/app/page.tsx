'use client';

import { useEffect, useState, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import FrequencyControl from '@/components/FrequencyControl';
import SpectrumVisualizer from '@/components/SpectrumVisualizer';
import WaterfallDisplay from '@/components/WaterfallDisplay';
import EmergencyAlertPanel from '@/components/EmergencyAlertPanel';
import MaritimeFrequencyPresets from '@/components/MaritimeFrequencyPresets';
import { useMaritimeMonitoring } from '@/hooks/useMaritimeMonitoring';
import {
  Activity, Radio, Settings, Volume2,
  Play, Square, MoreVertical, Cpu
} from 'lucide-react'

export default function Home() {
  const [status, setStatus] = useState('Checking...');
  const [deviceInfo, setDeviceInfo] = useState<{model?: string; serial?: string; driver?: string; hardware_connected?: boolean; device?: string}>({});
  const [rfGain, setRfGain] = useState([32.8]);
  const [frequency, setFrequency] = useState(156.8); // Marine CH16 default
  const [selectedChannel, setSelectedChannel] = useState('marine-ch16');
  const [antenna, setAntenna] = useState('A'); // SDRplay antenna selection
  
  const [activeDemodulators] = useState([
    { id: 1, freq: '156.36 MHz', mode: 'NFM', bandwidth: '12.5 kHz', status: 'active' },
    { id: 2, freq: '340.12 MHz', mode: 'DMR', bandwidth: '12.5 kHz', status: 'active' },
    { id: 3, freq: '108.30 MHz', mode: 'NFM', bandwidth: '6.0 kHz', status: 'idle' },
    { id: 4, freq: '450.23 MHz', mode: 'AM', bandwidth: '12.5 kHz', status: 'active' }
  ]);
  
  const [decoders, setDecoders] = useState<Record<string, boolean>>({
    'FT8/FT4': true,
    'Packet': false,
    'Pocsag': true,
    'AIS': false,
    'JS8': false
  });
  
  const channels = [
    { id: 'marine-ch16', name: 'Marine CH16', freq: '156.36 MHz', badge: 'VHF' },
    { id: 'aviation-guard', name: 'Aviation Guard', freq: '121.50 MHz', badge: 'Emergency' },
    { id: 'local-repeater', name: 'Local Repeater', freq: '145.290 MHz', badge: 'NFM' },
    { id: 'noaa-weather', name: 'NOAA Weather', freq: '162.550 MHz', badge: 'WX' },
    { id: 'dmr-tg1', name: 'DMR TG 1', freq: '450.125 MHz', badge: 'DMR' },
  ];
  
  const signalStats = [
    { label: 'STRENGTH', value: '-92.5', unit: 'dBm', trend: '+12.3 dB' },
    { label: 'SNR', value: '12.5', unit: 'dB', trend: null },
    { label: 'BANDWIDTH', value: '12.5', unit: 'kHz', trend: null },
    { label: 'FREQUENCY ERROR', value: '+25', unit: 'Hz', trend: null },
  ];

  // API function for SDR control (memoized)
  const tuneSDR = useCallback(async (newFreq: number, newGain?: number, newAntenna?: string) => {
    try {
      const response = await fetch('http://localhost:8000/sdr/tune', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          frequency: newFreq * 1e6,
          gain: newGain || rfGain[0],
          antenna: newAntenna || antenna
        })
      });
      if (response.ok) {
        setStatus('Connected');
      } else {
        setStatus('Error');
      }
    } catch {
      setStatus('Disconnected');
    }
  }, [rfGain, antenna]);

  // Maritime monitoring integration
  const {
    channel16Monitoring,
    lastAudioLevel,
    activeEvent,
    eventHistory,
    monitoringStatus,
    dscActivity,
    activityMap,
  acknowledgeEvent,
  } = useMaritimeMonitoring({ simulate: true });

  // Handle frequency changes (centralize SDR tuning)
  const handleFrequencyChange = useCallback((newFreq: number) => {
    setFrequency(newFreq);
    tuneSDR(newFreq);
  }, [tuneSDR]);

  // Handle gain changes
  const handleGainChange = (newGain: number[]) => {
    setRfGain(newGain);
    tuneSDR(frequency, newGain[0]);
  };

  // Handle antenna changes
  const handleAntennaChange = (newAntenna: string) => {
    setAntenna(newAntenna);
    tuneSDR(frequency, undefined, newAntenna);
  };

  // Check initial connection status
  const checkConnection = async () => {
    try {
      const response = await fetch('http://localhost:8000/sdr/status');
      if (response.ok) {
        const result = await response.json();
        setDeviceInfo({
          model: result.device_model || result.device,
            serial: result.serial,
            driver: result.driver,
            hardware_connected: result.hardware_connected,
            device: result.device
        });
        if (result.hardware_connected) {
          setStatus('Connected');
        } else {
          setStatus('No Hardware');
        }
      } else {
        setStatus('API Error');
      }
    } catch {
      setStatus('Disconnected');
    }
  };

  // Check connection on component mount
  useEffect(() => {
    checkConnection();
    // Check connection every 10 seconds
    const interval = setInterval(checkConnection, 10000);
    return () => clearInterval(interval);
  }, []);

  // Keyboard shortcuts for emergency quick tuning
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'F1') { e.preventDefault(); handleFrequencyChange(156.8); }
      if (e.key === 'F2') { e.preventDefault(); handleFrequencyChange(156.525); }
      if (e.key === 'F3') { e.preventDefault(); handleFrequencyChange(156.3); }
      if (e.key === 'F4') { e.preventDefault(); handleFrequencyChange(156.7); }
      if (e.key === 'F5') { e.preventDefault(); handleFrequencyChange(161.975); }
      if (e.key === 'F6') { e.preventDefault(); handleFrequencyChange(162.025); }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [handleFrequencyChange]);

  // When an emergency event requests tuning
  useEffect(() => {
    if (activeEvent) {
      // Auto tune only for high priority mayday/pan-pan if not already near the frequency
      if ((activeEvent.type === 'MAYDAY' || activeEvent.type === 'PAN-PAN') && Math.abs(frequency - activeEvent.frequencyMHz) > 0.002) {
        handleFrequencyChange(activeEvent.frequencyMHz);
      }
    }
  }, [activeEvent, frequency, handleFrequencyChange]);


  return (
    <div className="min-h-screen bg-slate-950">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur">
        <div className="flex items-center justify-between px-4 h-14">
          <div className="flex items-center gap-3 min-w-0">
            <h1 className="text-xl font-bold text-white whitespace-nowrap">Kenneth SDR</h1>
            <div className="flex items-center gap-2 flex-wrap">
              <Badge variant="outline" className="text-xs">OpenWebRX+ v2.1</Badge>
              {deviceInfo.model && (
                <Badge variant="outline" className="text-[10px] font-mono">
                  {deviceInfo.model}
                </Badge>
              )}
              {deviceInfo.serial && (
                <Badge variant="outline" className="text-[10px] font-mono">
                  SN:{deviceInfo.serial}
                </Badge>
              )}
              {deviceInfo.driver && (
                <Badge variant="outline" className="text-[10px] font-mono">
                  {deviceInfo.driver}
                </Badge>
              )}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge className={
              status === 'Connected'
                ? "bg-green-500/20 text-green-400 border-green-500/50"
                : status === 'Checking...'
                  ? "bg-yellow-500/20 text-yellow-400 border-yellow-500/50"
                  : status === 'No Hardware'
                    ? "bg-orange-500/20 text-orange-400 border-orange-500/50"
                    : "bg-red-500/20 text-red-400 border-red-500/50"
            }>
              <div className={`w-2 h-2 rounded-full mr-1.5 ${
                status === 'Connected'
                  ? "bg-green-500 animate-pulse"
                  : status === 'Checking...'
                    ? "bg-yellow-500 animate-pulse"
                    : status === 'No Hardware'
                      ? "bg-orange-500"
                      : "bg-red-500"
              }`} />
              {status}
            </Badge>
            <Button variant="ghost" size="icon">
              <Settings className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </header>

      <div className="flex h-[calc(100vh-3.5rem)]">
        {/* Left Sidebar */}
  <div className="w-72 border-r border-slate-800 bg-slate-900/30 p-4 space-y-4 overflow-y-auto">
          
          {/* Channel Manager */}
          <Card className="bg-slate-900/50 border-slate-800">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium flex items-center gap-2">
                <Radio className="h-4 w-4" />
                Channel Manager
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Tabs defaultValue="bookmarks" className="w-full">
                <TabsList className="grid w-full grid-cols-3 bg-slate-950">
                  <TabsTrigger value="bookmarks" className="text-xs data-[state=active]:bg-slate-800">
                    Bookmarks
                  </TabsTrigger>
                  <TabsTrigger value="tags" className="text-xs data-[state=active]:bg-slate-800">
                    Tags
                  </TabsTrigger>
                  <TabsTrigger value="history" className="text-xs data-[state=active]:bg-slate-800">
                    History
                  </TabsTrigger>
                </TabsList>
                <TabsContent value="bookmarks" className="mt-3 space-y-1">
                  {channels.map((channel) => (
                    <div
                      key={channel.id}
                      className={`flex items-center justify-between p-2 rounded cursor-pointer transition-colors ${
                        selectedChannel === channel.id 
                          ? 'bg-blue-500/20 border border-blue-500/50' 
                          : 'hover:bg-slate-800/50'
                      }`}
                      onClick={() => setSelectedChannel(channel.id)}
                    >
                      <div className="text-xs">
                        <div className="font-medium text-slate-200">{channel.name}</div>
                        <div className="text-slate-400">{channel.freq}</div>
                      </div>
                      <Badge variant="outline" className="text-xs">
                        {channel.badge}
                      </Badge>
                    </div>
                  ))}
                </TabsContent>
              </Tabs>
            </CardContent>
          </Card>

          {/* I/O & Gain */}
          <Card className="bg-slate-900/50 border-slate-800">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium flex items-center gap-2">
                <Volume2 className="h-4 w-4" />
                I/O & Gain
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label className="text-xs text-slate-400">Input Device</Label>
                <Select defaultValue="rtl-sdr">
                  <SelectTrigger className="h-8 bg-slate-950 border-slate-700">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="rtl-sdr">RTL-SDR V3 (0)</SelectItem>
                    <SelectItem value="hackrf">HackRF One</SelectItem>
                    <SelectItem value="sdrplay">SDRPlay RSPdx</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <Label className="text-xs text-slate-400">RF Gain</Label>
                  <span className="text-xs text-slate-300 font-mono">{rfGain[0].toFixed(1)} dB</span>
                </div>
                <Slider
                  value={rfGain}
                  onValueChange={handleGainChange}
                  max={49.6}
                  step={0.1}
                  className="w-full"
                />
              </div>

              <div className="flex items-center justify-between">
                <Label htmlFor="agc" className="text-xs text-slate-400">AGC</Label>
                <Switch id="agc" />
              </div>
            </CardContent>
          </Card>

          {/* Frequency Control */}
          <FrequencyControl
            frequency={frequency}
            onFrequencyChange={handleFrequencyChange}
            antenna={antenna}
            onAntennaChange={handleAntennaChange}
            min={1}
            max={6000}
            step={0.01}
          />

          {/* Malta Maritime Presets (new) */}
          <MaritimeFrequencyPresets
            currentFrequency={frequency}
            onTune={handleFrequencyChange}
            activityMap={activityMap}
          />

          {/* Decoders */}
          <Card className="bg-slate-900/50 border-slate-800">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-medium flex items-center gap-2">
                <Cpu className="h-4 w-4" />
                Decoders
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-4 gap-2">
                {Object.entries(decoders).map(([name, active]) => (
                  <Button
                    key={name}
                    variant={active ? "default" : "outline"}
                    size="sm"
                    className="h-8 text-xs"
                    onClick={() => setDecoders(prev => ({ ...prev, [name]: !prev[name] }))}
                  >
                    {name}
                  </Button>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Main Content */}
        <div className="flex-1 flex flex-col">
          {/* Top Controls */}
          <div className="border-b border-slate-800 bg-slate-900/30 p-4">
            <div className="grid grid-cols-4 gap-4">
              {/* Active Demodulators */}
              <Card className="bg-slate-900/50 border-slate-800">
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm font-medium">Active Demodulators</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    {activeDemodulators.map(demod => (
                      <div key={demod.id} className="flex items-center justify-between p-2 bg-slate-950 rounded">
                        <div className="flex items-center gap-3">
                          <div className={`w-2 h-2 rounded-full ${
                            demod.status === 'active' ? 'bg-green-500 animate-pulse' : 'bg-slate-600'
                          }`} />
                          <div>
                            <div className="text-xs font-medium">{demod.freq}</div>
                            <div className="text-xs text-slate-400">{demod.mode} • {demod.bandwidth}</div>
                          </div>
                        </div>
                        <Button variant="ghost" size="icon" className="h-6 w-6">
                          <MoreVertical className="h-3 w-3" />
                        </Button>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              {/* Advanced Filtering */}
              <Card className="bg-slate-900/50 border-slate-800">
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm font-medium">Advanced Filtering</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex items-center justify-between">
                    <Label className="text-xs">Bandpass</Label>
                    <div className="flex gap-2">
                      <Input className="h-7 w-20 bg-slate-950" placeholder="300" />
                      <Input className="h-7 w-20 bg-slate-950" placeholder="3000" />
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <Label className="text-xs">Notch Filter</Label>
                    <Switch />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label className="text-xs">Noise Reduction</Label>
                    <Select defaultValue="moderate">
                      <SelectTrigger className="h-7 w-24 bg-slate-950 border-slate-700">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="off">Off</SelectItem>
                        <SelectItem value="light">Light</SelectItem>
                        <SelectItem value="moderate">Moderate</SelectItem>
                        <SelectItem value="heavy">Heavy</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </CardContent>
              </Card>

              {/* Signal Statistics */}
              <Card className="bg-slate-900/50 border-slate-800">
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm font-medium">Signal Statistics</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 gap-3">
                    {signalStats.map((stat, idx) => (
                      <div key={idx}>
                        <div className="text-xs text-slate-400">{stat.label}</div>
                        <div className="flex items-baseline gap-1">
                          <span className="text-lg font-bold text-white">{stat.value}</span>
                          <span className="text-xs text-slate-400">{stat.unit}</span>
                        </div>
                        {stat.trend && (
                          <div className="text-xs text-green-400">{stat.trend}</div>
                        )}
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              {/* Maritime Emergency Alert Panel */}
              <EmergencyAlertPanel
                channel16Monitoring={channel16Monitoring}
                lastAudioLevel={lastAudioLevel}
                activeEvent={activeEvent}
                eventHistory={eventHistory}
                onAcknowledge={acknowledgeEvent}
                onTune={handleFrequencyChange}
                monitoringStatus={monitoringStatus}
                dscActivity={dscActivity}
              />
            </div>
          </div>

          {/* Spectrum & Waterfall */}
          <div className="flex-1 flex flex-col p-4">
            <Card className="flex-1 bg-slate-900/50 border-slate-800">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-sm font-medium flex items-center gap-2">
                    <Activity className="h-4 w-4" />
                    RF Spectrum & Waterfall
                  </CardTitle>
                  <div className="flex gap-2">
                    <Button size="sm" variant="ghost">
                      <Play className="h-3 w-3 mr-1" />
                      Record
                    </Button>
                    <Button size="sm" variant="ghost">
                      <Square className="h-3 w-3 mr-1" />
                      Stop
                    </Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="flex-1 flex flex-col gap-2">
                <div className="flex-1 bg-slate-950 rounded p-2" style={{ minHeight: '200px' }}>
                  <SpectrumVisualizer
                    frequency={frequency}
                    sampleRate={2.0}
                    width={760}
                    height={180}
                    className="w-full h-full"
                  />
                </div>
                <div className="flex-1 bg-slate-950 rounded p-2" style={{ minHeight: '200px' }}>
                  <WaterfallDisplay
                    frequency={frequency}
                    sampleRate={2.0}
                    width={760}
                    height={180}
                    className="w-full h-full"
                  />
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}
