import { test, expect } from '@playwright/test';

/**
 * PRD Requirement: Core Identity and Mission
 * The Kenneth identity and mission statement must NEVER change
 */
test.describe('Kenneth Core Identity [PRD: Executive Summary]', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('CRITICAL: Must display Kenneth title', async ({ page }) => {
    // PRD: H1 Title must ALWAYS be "Kenneth"
    const title = await page.locator('h1').first();
    await expect(title).toHaveText('Kenneth');
    
    // Verify it's prominently displayed
    await expect(title).toBeVisible();
  });

  test('CRITICAL: Must display mission goals', async ({ page }) => {
    // PRD: Subtitle must ALWAYS be "Goals: 1. Detect bad actors, 2. Help those in distress"
    const mission = page.locator('text=Goals: 1. Detect bad actors, 2. Help those in distress');
    await expect(mission).toBeVisible();
    
    // Ensure it's near the title (within same viewport)
    const titleBox = await page.locator('h1').first().boundingBox();
    const missionBox = await mission.boundingBox();
    if (titleBox && missionBox) {
      expect(Math.abs(titleBox.y - missionBox.y)).toBeLessThan(200);
    }
  });

  test('Should indicate operational status', async ({ page }) => {
    // PRD: System must show operational readiness
    const statusIndicators = [
      page.locator('text=/operational/i'),
      page.locator('text=/online/i'),
      page.locator('text=/ready/i'),
      page.locator('[data-testid="status-indicator"]'),
      page.locator('.status-badge')
    ];
    
    let foundStatus = false;
    for (const indicator of statusIndicators) {
      if (await indicator.isVisible().catch(() => false)) {
        foundStatus = true;
        break;
      }
    }
    
    expect(foundStatus).toBeTruthy();
  });
});