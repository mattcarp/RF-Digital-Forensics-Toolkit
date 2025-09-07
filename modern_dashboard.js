// Kenneth RF Intelligence Dashboard - Modern JavaScript
let ws = null;
let isRecording = false;
let audioData = [];
let map = null;
let vesselMarkers = [];

// Initialize the dashboard when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    initializeWebSocket();
    initializeControls();
    initializeMap();
    initializePlots();
});

// WebSocket Connection Management
function initializeWebSocket() {
    const wsUrl = 'ws://localhost:8000/ws';
    
    ws = new WebSocket(wsUrl);
    
    ws.onopen = () => {
        console.log('WebSocket connected');
        updateStatus('processing-status', true, 'AI Processing');
    };
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleWebSocketMessage(data);
    };
    
    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        updateStatus('processing-status', false, 'Connection Error');
    };
    
    ws.onclose = () => {
        console.log('WebSocket disconnected');
        updateStatus('processing-status', false, 'Disconnected');
        // Attempt to reconnect after 3 seconds
        setTimeout(initializeWebSocket, 3000);
    };
}

// Handle incoming WebSocket messages
function handleWebSocketMessage(data) {
    switch(data.type) {
        case 'spectrum':
            updateSpectrum(data.data);
            break;
        case 'audio':
            updateAudioWaveform(data.data);
            break;
        case 'vessel':
            updateVessel(data.data);
            break;
        case 'threat':
            addThreatAlert(data.data);
            break;
        case 'transcription':
            updateTranscription(data.data);
            break;
        case 'signal_strength':
            updateSignalStrength(data.data);
            break;
        case 'frequency_change':
            updateFrequency(data.data);
            break;
        case 'emotions':
            updateEmotionMeters(data.data);
            break;
        case 'emotion_alert':
            handleEmotionAlert(data.data);
            break;
    }
}

// Initialize control elements
function initializeControls() {
    // Frequency Slider
    const freqSlider = document.getElementById('freq-slider');
    const freqDisplay = document.querySelector('.freq-value');
    
    freqSlider.addEventListener('input', (e) => {
        const freq = parseFloat(e.target.value);
        freqDisplay.textContent = freq.toFixed(3);
        sendFrequencyChange(freq);
    });
    
    // Band Preset Buttons
    document.querySelectorAll('.preset-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const freq = parseFloat(btn.dataset.freq);
            selectPreset(btn, freq);
        });
    });
    
    // Gain Controls
    const lnaGain = document.getElementById('lna-gain');
    const vgaGain = document.getElementById('vga-gain');
    
    lnaGain.addEventListener('input', (e) => {
        document.getElementById('lna-value').textContent = e.target.value;
        sendGainUpdate('lna', e.target.value);
    });
    
    vgaGain.addEventListener('input', (e) => {
        document.getElementById('vga-value').textContent = e.target.value;
        sendGainUpdate('vga', e.target.value);
    });
}

// Initialize Leaflet Map
function initializeMap() {
    // Malta coordinates
    const maltaCenter = [35.9375, 14.3754];
    
    map = L.map('maritime-map').setView(maltaCenter, 10);
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors',
        maxZoom: 18
    }).addTo(map);
    
    // Add initial marker for Malta
    L.marker(maltaCenter).addTo(map)
        .bindPopup('Malta Maritime Zone')
        .openPopup();
}

// Initialize Plotly Plots
function initializePlots() {
    // Initialize Spectrum Plot
    const spectrumLayout = {
        title: '',
        xaxis: {
            title: 'Frequency (MHz)',
            gridcolor: '#e5e7eb',
            zerolinecolor: '#e5e7eb'
        },
        yaxis: {
            title: 'Power (dBm)',
            gridcolor: '#e5e7eb',
            zerolinecolor: '#e5e7eb'
        },
        margin: { t: 30, b: 40, l: 50, r: 20 },
        paper_bgcolor: '#f8f9fa',
        plot_bgcolor: '#ffffff',
        font: { family: 'Inter', size: 11 }
    };
    
    const spectrumData = [{
        x: [],
        y: [],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#4f46e5', width: 2 },
        fill: 'tozeroy',
        fillcolor: 'rgba(79, 70, 229, 0.1)'
    }];
    
    Plotly.newPlot('spectrum-plot', spectrumData, spectrumLayout, {
        displayModeBar: false,
        responsive: true
    });
    
    // Initialize Waveform Plot
    const waveformLayout = {
        title: '',
        xaxis: {
            title: 'Time',
            showticklabels: false,
            gridcolor: '#e5e7eb'
        },
        yaxis: {
            title: 'Amplitude',
            gridcolor: '#e5e7eb'
        },
        margin: { t: 10, b: 30, l: 50, r: 20 },
        paper_bgcolor: '#f8f9fa',
        plot_bgcolor: '#ffffff',
        font: { family: 'Inter', size: 11 }
    };
    
    const waveformData = [{
        x: [],
        y: [],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#10b981', width: 1 }
    }];
    
    Plotly.newPlot('waveform', waveformData, waveformLayout, {
        displayModeBar: false,
        responsive: true
    });
}

// Update Functions
function updateSpectrum(data) {
    const update = {
        x: [data.frequencies],
        y: [data.powers]
    };
    
    Plotly.restyle('spectrum-plot', update);
}

function updateAudioWaveform(data) {
    const update = {
        x: [Array.from({length: data.samples.length}, (_, i) => i)],
        y: [data.samples]
    };
    
    Plotly.restyle('waveform', update);
    
    if (isRecording) {
        audioData.push(...data.samples);
    }
}

function updateVessel(vessel) {
    // Update vessel list
    const vesselList = document.getElementById('vessel-list');
    const existingVessel = document.querySelector(`[data-vessel-id="${vessel.id}"]`);
    
    const vesselHTML = `
        <div class="vessel-item" data-vessel-id="${vessel.id}">
            <span class="vessel-name">${vessel.name || 'UNKNOWN'}</span>
            <span class="vessel-status ${vessel.suspicious ? 'suspicious' : ''}">${vessel.status || 'Active'}</span>
        </div>
    `;
    
    if (existingVessel) {
        existingVessel.outerHTML = vesselHTML;
    } else {
        vesselList.insertAdjacentHTML('beforeend', vesselHTML);
    }
    
    // Update map marker
    if (vessel.position) {
        const marker = L.marker([vessel.position.lat, vessel.position.lon])
            .bindPopup(`<b>${vessel.name}</b><br>${vessel.status}`);
        
        if (vessel.suspicious) {
            marker.setIcon(L.divIcon({
                className: 'vessel-marker-suspicious',
                html: '🚢',
                iconSize: [20, 20]
            }));
        }
        
        marker.addTo(map);
        vesselMarkers.push(marker);
    }
}

function addThreatAlert(threat) {
    const threatList = document.getElementById('threat-list');
    const alertClass = threat.level === 'high' ? 'danger' : '';
    
    const alertHTML = `
        <div class="alert-item ${alertClass}">
            <div class="alert-title">${threat.level.charAt(0).toUpperCase() + threat.level.slice(1)} Threat</div>
            <div class="alert-desc">${threat.description}</div>
            <div class="alert-time">Just now</div>
        </div>
    `;
    
    threatList.insertAdjacentHTML('afterbegin', alertHTML);
    
    // Keep only last 5 alerts
    const alerts = threatList.querySelectorAll('.alert-item');
    if (alerts.length > 5) {
        alerts[alerts.length - 1].remove();
    }
}

function updateTranscription(data) {
    const transcriptionDiv = document.getElementById('transcription-text');
    if (!transcriptionDiv) return;
    
    let emotionSummary = '';
    if (data.emotions) {
        const highEmotions = [];
        for (const [emotion, value] of Object.entries(data.emotions)) {
            if (typeof value === 'number' && value > 0.5) {
                highEmotions.push(`${emotion}: ${Math.round(value * 100)}%`);
            }
        }
        if (highEmotions.length > 0) {
            emotionSummary = `<div style="color: #ff6b6b; font-size: 12px; margin-top: 5px;">Detected: ${highEmotions.join(', ')}</div>`;
        }
    }
    
    const timestamp = data.timestamp ? new Date(data.timestamp).toLocaleTimeString() : new Date().toLocaleTimeString();
    const newEntry = `<div style="margin-bottom: 10px;">
        <span style="color: #94a3b8; font-size: 11px;">[${timestamp}]</span> 
        ${data.text || data}
        ${emotionSummary}
    </div>`;
    
    transcriptionDiv.innerHTML = newEntry + transcriptionDiv.innerHTML;
    
    // Keep only last 20 entries
    const entries = transcriptionDiv.querySelectorAll('div');
    if (entries.length > 20) {
        for (let i = 20; i < entries.length; i++) {
            entries[i].remove();
        }
    }
}

function updateSignalStrength(strength) {
    // Update signal bars
    const bars = document.querySelectorAll('.signal-bar');
    const activeCount = Math.ceil((strength + 100) / 20); // Convert dBm to bar count
    
    bars.forEach((bar, index) => {
        if (index < activeCount) {
            bar.classList.add('active');
        } else {
            bar.classList.remove('active');
        }
    });
    
    // Update signal value
    document.getElementById('signal-value').textContent = `${strength} dBm`;
}

function updateFrequency(freq) {
    document.querySelector('.freq-value').textContent = freq.toFixed(3);
    document.getElementById('freq-slider').value = freq;
}

// Control Functions
function selectPreset(btn, freq) {
    // Update active state
    document.querySelectorAll('.preset-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    
    // Update frequency
    updateFrequency(freq);
    sendFrequencyChange(freq);
}

function sendFrequencyChange(freq) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({
            type: 'frequency_change',
            frequency: freq
        }));
    }
}

function sendGainUpdate(type, value) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({
            type: 'gain_update',
            gain_type: type,
            value: parseInt(value)
        }));
    }
}

// Update emotion meters
function updateEmotionMeters(data) {
    if (!data.states) return;
    
    const emotions = ['stress', 'panic', 'exhaustion', 'fear', 'confidence'];
    
    emotions.forEach(emotion => {
        const value = data.states[emotion] || 0;
        const percentage = Math.round(value * 100);
        
        const meter = document.getElementById(`${emotion}-meter`);
        const valueDisplay = document.getElementById(`${emotion}-value`);
        
        if (meter) {
            meter.style.width = `${percentage}%`;
        }
        if (valueDisplay) {
            valueDisplay.textContent = `${percentage}%`;
        }
    });
    
    // Update trends
    if (data.trends) {
        updateEmotionTrends(data.trends);
    }
}

// Update emotion trends
function updateEmotionTrends(trends) {
    const trendStatus = document.getElementById('trend-status');
    if (!trendStatus) return;
    
    let criticalEmotions = [];
    let risingEmotions = [];
    
    for (const [emotion, data] of Object.entries(trends)) {
        if (data.current > 0.7) {
            criticalEmotions.push(emotion);
        }
        if (data.trend === 'increasing' && data.current > 0.5) {
            risingEmotions.push(emotion);
        }
    }
    
    if (criticalEmotions.length > 0) {
        trendStatus.textContent = ` Critical: ${criticalEmotions.join(', ')}`;
        trendStatus.className = 'trend-status critical';
    } else if (risingEmotions.length > 0) {
        trendStatus.textContent = ` Rising: ${risingEmotions.join(', ')}`;
        trendStatus.className = 'trend-status warning';
    } else {
        trendStatus.textContent = ' Stable';
        trendStatus.className = 'trend-status';
    }
}

// Handle emotion alerts
function handleEmotionAlert(alert) {
    const alertItem = document.createElement('div');
    alertItem.className = alert.severity === 'CRITICAL' ? 'alert-item danger' : 'alert-item';
    
    alertItem.innerHTML = `
        <div class="alert-title"> Emotional Alert: ${alert.emotion}</div>
        <div class="alert-desc">
            Level: ${Math.round(alert.value * 100)}% | 
            Severity: ${alert.severity} | 
            ${new Date(alert.timestamp).toLocaleTimeString()}
        </div>
    `;
    
    const alertList = document.getElementById('alert-list');
    if (alertList) {
        alertList.insertBefore(alertItem, alertList.firstChild);
        
        // Keep only last 10 alerts
        while (alertList.children.length > 10) {
            alertList.removeChild(alertList.lastChild);
        }
    }
}

// Audio Recording Functions
function startRecording() {
    isRecording = true;
    audioData = [];
    updateStatus('recording-status', true, 'Recording On');
    
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'start_recording' }));
    }
}

function stopRecording() {
    isRecording = false;
    updateStatus('recording-status', false, 'Recording Off');
    
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: 'stop_recording' }));
    }
}

function playRecording() {
    if (audioData.length === 0) {
        alert('No recording available');
        return;
    }
    
    // Create audio context and play back the recorded data
    const audioContext = new (window.AudioContext || window.webkitAudioContext)();
    const buffer = audioContext.createBuffer(1, audioData.length, 44100);
    const channelData = buffer.getChannelData(0);
    
    for (let i = 0; i < audioData.length; i++) {
        channelData[i] = audioData[i];
    }
    
    const source = audioContext.createBufferSource();
    source.buffer = buffer;
    source.connect(audioContext.destination);
    source.start();
}

// Utility Functions
function updateStatus(elementId, active, text) {
    const element = document.getElementById(elementId);
    if (element) {
        if (active) {
            element.classList.add('status-active');
        } else {
            element.classList.remove('status-active');
        }
        if (text) {
            element.textContent = text;
        }
    }
}

// Performance Monitoring
setInterval(() => {
    if (document.getElementById('perf-stats').style.display !== 'none') {
        // Simulate performance stats (in production, get real values)
        document.getElementById('cpu-usage').textContent = `${Math.floor(Math.random() * 30 + 10)}%`;
        document.getElementById('memory-usage').textContent = `${Math.floor(Math.random() * 200 + 400)} MB`;
        document.getElementById('buffer-usage').textContent = `${Math.floor(Math.random() * 40 + 20)}%`;
        document.getElementById('fps').textContent = '60';
    }
}, 1000);

// Keyboard Shortcuts
document.addEventListener('keydown', (e) => {
    // Toggle performance stats with 'P'
    if (e.key === 'p' || e.key === 'P') {
        const perfStats = document.getElementById('perf-stats');
        perfStats.style.display = perfStats.style.display === 'none' ? 'block' : 'none';
    }
    
    // Start/Stop recording with 'R'
    if (e.key === 'r' || e.key === 'R') {
        if (isRecording) {
            stopRecording();
        } else {
            startRecording();
        }
    }
});

// Export for testing
window.dashboardAPI = {
    sendFrequencyChange,
    sendGainUpdate,
    startRecording,
    stopRecording,
    playRecording
};
