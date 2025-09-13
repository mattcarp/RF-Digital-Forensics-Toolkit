#!/bin/bash
# HackRF Valletta Signal Intelligence Suite
# No GQRX needed - pure command-line RF domination!

clear
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║     🇲🇹 VALLETTA RF INTELLIGENCE COMMAND CENTER 🇲🇹        ║"
echo "║         HackRF One Signal Interception Suite             ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""
echo "📍 Location: Central Valletta, Malta"
echo "📡 Device: HackRF One (Serial: $(hackrf_info 2>/dev/null | grep Serial | cut -d' ' -f3))"
echo "🌊 Grand Harbour: Heavy maritime traffic expected"
echo "✈️  Malta Airport: 8km away - strong aviation signals"
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "                    QUICK START MENU"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "1) 📻 FM RADIO STATIONS (Guaranteed Audio)"
echo "   ./fm_live.sh"
echo "   Popular: 103.7 MHz (Magic), 93.7 MHz (Radju Malta)"
echo ""
echo "2) ✈️  AVIATION BAND (Malta Airport)"
echo "   ./aviation_scanner.sh"
echo "   Hear pilots talking to Malta Tower!"
echo ""
echo "3) 🚢 MARITIME SCANNER (Grand Harbour)"
echo "   ./fm_live.sh 156800000  (Channel 16 Emergency)"
echo "   ./fm_live.sh 156050000  (Port Operations)"
echo ""
echo "4) 🔍 SIGNAL HUNTER (Find Active Transmissions)"
echo "   python3 signal_hunter.py"
echo "   Scans all known frequencies for activity"
echo ""
echo "5) 📊 SPECTRUM WATERFALL (See Everything)"
echo "   hackrf_sweep -f 80:1000 -w 1000000"
echo "   Full spectrum analysis 80-1000 MHz"
echo ""
echo "═══════════════════════════════════════════════════════════"
echo "                   ADVANCED TOOLS"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "🎯 SPECIFIC FREQUENCY MONITORING:"
echo "   hackrf_transfer -r - -f [FREQ_HZ] -s 2000000 -a 1 | xxd"
echo ""
echo "📡 ADS-B AIRCRAFT TRACKING (1090 MHz):"
echo "   dump1090 --device-type hackrf --freq 1090000000"
echo ""
echo "🚢 AIS SHIP TRACKING (161.975/162.025 MHz):"
echo "   rtl_ais -r 162025000"
echo ""
echo "═══════════════════════════════════════════════════════════"
echo ""

# Quick device check
echo -n "🔌 HackRF Status: "
if hackrf_info &>/dev/null; then
    echo "✅ CONNECTED AND READY!"
    echo ""
    echo "👉 Type the number (1-5) to start, or run commands directly"
    echo "Press Ctrl+C anytime to stop listening"
    echo ""
    
    read -p "Your choice: " choice
    
    case $choice in
        1) ./fm_live.sh ;;
        2) ./aviation_scanner.sh ;;
        3) ./fm_live.sh 156800000 ;;
        4) python3 signal_hunter.py ;;
        5) hackrf_sweep -f 80:1000 -w 1000000 ;;
        *) echo "Running: $choice"; eval $choice ;;
    esac
else
    echo "❌ NOT DETECTED"
    echo "Check USB connection and try: hackrf_info"
fi
