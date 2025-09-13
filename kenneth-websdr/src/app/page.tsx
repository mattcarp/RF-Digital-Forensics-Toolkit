'use client';

import { useEffect, useState, useRef } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { 
  Activity, Radio, Settings, Volume2,
  Play, Square, MoreVertical, Cpu,
  Shield, Mic, Headphones, Speaker,
  Filter, BarChart3, Zap
} from 'lucide-react'

export default function Home() {
  const [status, setStatus] = useState('Connected');
  const [rfGain, setRfGain] = useState([32.8]);
  const [selectedChannel, setSelectedChannel] = useState('marine-ch16');
  const spectrumCanvasRef = useRef<HTMLCanvasElement>(null);
  const waterfallCanvasRef = useRef<HTMLCanvasElement>(null);
  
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
  
  useEffect(() => {
    // Initialize spectrum visualization
    const drawSpectrum = () => {
      const canvas = spectrumCanvasRef.current;
      if (!canvas) return;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;
      
      ctx.fillStyle = '#0f172a';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      
      // Draw spectrum lines
      ctx.strokeStyle = '#10b981';
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let i = 0; i < canvas.width; i++) {
        const y = canvas.height - (Math.random() * canvas.height * 0.7 + canvas.height * 0.1);
        if (i === 0) ctx.moveTo(i, y);
        else ctx.lineTo(i, y);
      }
      ctx.stroke();
    };
    
    // Initialize waterfall
    const drawWaterfall = () => {
      const canvas = waterfallCanvasRef.current;
      if (!canvas) return;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;
      
      const gradient = ctx.createLinearGradient(0, 0, 0, canvas.height);
      gradient.addColorStop(0, '#0f172a');
      gradient.addColorStop(0.5, '#1e293b');
      gradient.addColorStop(1, '#0f172a');
      ctx.fillStyle = gradient;
      ctx.fillRect(0, 0, canvas.width, canvas.height);
    };
    
    const interval = setInterval(() => {
      drawSpectrum();
      drawWaterfall();
    }, 100);
    
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="min-h-screen bg-slate-950">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur">
        <div className="flex items-center justify-between px-4 h-14">
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold text-white">Kenneth SDR</h1>
            <Badge variant="outline" className="text-xs">
              OpenWebRX+ v2.1
            </Badge>
          </div>
          <div className="flex items-center gap-2">
            <Badge className="bg-green-500/20 text-green-400 border-green-500/50">
              <div className="w-2 h-2 rounded-full bg-green-500 mr-1.5 animate-pulse" />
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
                  onValueChange={setRfGain}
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
            <div className="grid grid-cols-3 gap-4">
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
                <div className="flex-1 bg-slate-950 rounded relative">
                  <canvas 
                    ref={spectrumCanvasRef}
                    className="absolute inset-0 w-full h-full"
                    width={800}
                    height={200}
                  />
                </div>
                <div className="flex-1 bg-slate-950 rounded relative">
                  <canvas 
                    ref={waterfallCanvasRef}
                    className="absolute inset-0 w-full h-full"
                    width={800}
                    height={200}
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
