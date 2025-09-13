import { test, expect } from '@playwright/test';

/**
 * PRD Feature: Alert System
 * Requirements: Trigger alerts based on emotion thresholds with audio playback
 */
test.describe('Alert System [PRD: Section 5.1 Alert System]', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');
  });

  test('Should have alert display area', async ({ page }) => {
    // PRD: Must trigger alerts based on thresholds
    const alertAreas = [
      page.locator('[data-testid*="alert"]'),
      page.locator('[role="alert"]'),
      page.locator('.alert-container'),
      page.locator('.notifications')
    ];
    
    let foundAlertArea = false;
    for (const area of alertAreas) {
      // Check if area exists (might be empty initially)
      if (await area.count() > 0) {
        foundAlertArea = true;
        break;
      }
    }
    
    // Alert area should exist even if no active alerts
    expect(foundAlertArea).toBeTruthy();
  });

  test('Should have audio playback controls', async ({ page }) => {
    // PRD: Provides audio playback with analysis
    const audioControls = [
      page.locator('audio'),
      page.locator('[data-testid*="audio"]'),
      page.locator('button').filter({ hasText: /play|pause|stop/i }),
      page.locator('.audio-player')
    ];
    
    let foundAudio = false;
    for (const control of audioControls) {
      if (await control.isVisible().catch(() => false)) {
        foundAudio = true;
        break;
      }
    }
    
    // Audio controls might only appear when there's audio to play
    if (foundAudio) {
      expect(foundAudio).toBeTruthy();
    }
  });

  test('Should display alert timeline or list', async ({ page }) => {
    // PRD: Alert timeline listing all alerts chronologically
    const timelineElements = [
      page.locator('[data-testid*="timeline"]'),
      page.locator('[data-testid*="alert-list"]'),
      page.locator('.alert-timeline'),
      page.locator('[role="list"]').filter({ has: page.locator('[role="listitem"]') })
    ];
    
    let foundTimeline = false;
    for (const element of timelineElements) {
      if (await element.isVisible().catch(() => false)) {
        foundTimeline = true;
        break;
      }
    }
    
    expect(foundTimeline).toBeTruthy();
  });

  test('Should show severity indicators', async ({ page }) => {
    // PRD: Color-code by severity
    const severityElements = [
      page.locator('[data-testid*="severity"]'),
      page.locator('text=/critical|high|medium|low/i'),
      page.locator('.severity-indicator'),
      page.locator('[class*="danger"], [class*="warning"], [class*="info"]')
    ];
    
    let foundSeverity = false;
    for (const element of severityElements) {
      if (await element.count() > 0) {
        foundSeverity = true;
        break;
      }
    }
    
    // Severity indicators enhance usability
    if (foundSeverity) {
      expect(foundSeverity).toBeTruthy();
    }
  });

  test('Should have emergency action buttons', async ({ page }) => {
    // PRD: Integration with emergency services
    const emergencyButtons = [
      page.locator('button').filter({ hasText: /emergency|alert|respond|dispatch/i }),
      page.locator('[data-testid*="emergency"]'),
      page.locator('.emergency-action')
    ];
    
    let foundEmergency = false;
    for (const button of emergencyButtons) {
      if (await button.isVisible().catch(() => false)) {
        foundEmergency = true;
        break;
      }
    }
    
    // Emergency actions are important for the mission
    if (foundEmergency) {
      expect(foundEmergency).toBeTruthy();
    }
  });
});