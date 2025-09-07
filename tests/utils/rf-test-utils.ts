import { Page, expect } from '@playwright/test';

/**
 * Test Utilities for RF Digital Forensics Toolkit
 * Reusable functions for common testing operations
 */

export class RFTestUtils {
  constructor(private page: Page) {}

  /**
   * Tune to a specific frequency
   */
  async tuneToFrequency(freq: number): Promise<void> {
    const freqInput = this.page.locator('input[type="number"]').first();
    await freqInput.fill(freq.toString());
    await freqInput.press('Enter');
    await this.page.waitForTimeout(500);
  }

  /**
   * Select demodulation mode
   */
  async selectMode(mode: 'AM' | 'FM' | 'NFM' | 'SSB' | 'CW'): Promise<void> {
    const modeSelector = this.page.locator('select').first();
    try {
      await modeSelector.selectOption(mode);
    } catch {
      // Try alternative mode names
      const alternatives: Record<string, string[]> = {
        'NFM': ['Narrow FM', 'NBFM'],
        'FM': ['Wide FM', 'WFM'],
        'SSB': ['USB', 'LSB']
      };
      
      if (alternatives[mode]) {
        for (const alt of alternatives[mode]) {
          try {
            await modeSelector.selectOption(alt);
            break;
          } catch {}
        }
      }
    }
  }

  /**
   * Check if SDR is connected
   */
  async isSDRConnected(): Promise<boolean> {
    const connected = await this.page.locator('text=/connected|online|operational/i').count();
    const disconnected = await this.page.locator('text=/no sdr|disconnected|offline/i').count();
    return connected > 0 && disconnected === 0;
  }

  /**
   * Get current signal strength
   */
  async getSignalStrength(): Promise<string | null> {
    const indicators = [
      this.page.locator('[class*="signal"]'),
      this.page.locator('[class*="rssi"]'),
      this.page.locator('.s-meter')
    ];
    
    for (const indicator of indicators) {
      if (await indicator.count() > 0) {
        return await indicator.first().textContent();
      }
    }
    return null;
  }

  /**
   * Check if waterfall is rendering
   */
  async isWaterfallActive(): Promise<boolean> {
    const canvas = this.page.locator('canvas').first();
    if (await canvas.count() === 0) return false;
    
    // Take two screenshots and compare
    const shot1 = await canvas.screenshot();
    await this.page.waitForTimeout(500);
    const shot2 = await canvas.screenshot();
    
    // If screenshots differ, waterfall is updating
    return !shot1.equals(shot2);
  }

  /**
   * Maritime frequency presets
   */
  static readonly FREQUENCIES = {
    MARINE_CH16: 156.8,
    MARINE_CH70: 156.525,
    AVIATION_EMERGENCY: 121.5,
    MILITARY_EMERGENCY: 243.0,
    ISS: 145.8,
    NOAA_WX1: 162.550,
    NOAA_WX2: 162.400,
    AIS: 161.975
  };

  /**
   * Quick tune to maritime frequencies
   */
  async tuneToMarine(channel: number): Promise<void> {
    const marineFreqs: Record<number, number> = {
      16: 156.8,
      70: 156.525,
      6: 156.3,
      13: 156.65,
      87: 161.975, // AIS 1
      88: 162.025  // AIS 2
    };
    
    if (marineFreqs[channel]) {
      await this.tuneToFrequency(marineFreqs[channel]);
    }
  }
}
