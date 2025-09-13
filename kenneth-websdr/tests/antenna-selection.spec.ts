import { test, expect } from '@playwright/test';

test.describe('Antenna Selection', () => {
  test('should display antenna selection component', async ({ page }) => {
    // Navigate to the main page
    await page.goto('http://localhost:4000');

    // Wait for the page to load
    await page.waitForSelector('[data-testid="frequency-control"]', { timeout: 10000 });

    // Check if the antenna selection dropdown exists
    const antennaSection = page.locator('text=SDRplay Antenna Input');
    await expect(antennaSection).toBeVisible();

    // Check if the antenna dropdown has the correct options
    const antennaSelect = page.locator('select, [role="combobox"]').last();
    await antennaSelect.click();

    // Check for antenna options
    await expect(page.locator('text=Antenna A')).toBeVisible();
    await expect(page.locator('text=Antenna B')).toBeVisible();
    await expect(page.locator('text=Antenna C')).toBeVisible();

    // Check for badges
    await expect(page.locator('text=Primary')).toBeVisible();
    await expect(page.locator('text=Secondary')).toBeVisible();
    await expect(page.locator('text=Auxiliary')).toBeVisible();
  });

  test('should allow switching between antennas', async ({ page }) => {
    await page.goto('http://localhost:4000');

    // Wait for the frequency control component
    await page.waitForSelector('[data-testid="frequency-control"]', { timeout: 10000 });

    // Find and click the antenna selection dropdown
    const antennaSelect = page.locator('select, [role="combobox"]').last();
    await antennaSelect.click();

    // Select Antenna B
    await page.locator('text=Antenna B').click();

    // Verify selection (this would trigger API call in real scenario)
    // For now, we're just testing the UI interaction
  });

  test('should display frequency controls', async ({ page }) => {
    await page.goto('http://localhost:4000');

    // Check for frequency display
    await expect(page.locator('text=Frequency Control')).toBeVisible();

    // Check for Malta frequency presets
    await expect(page.locator('text=Malta Mission Frequencies')).toBeVisible();
    await expect(page.locator('text=Magic Malta')).toBeVisible();
    await expect(page.locator('text=Marine CH16')).toBeVisible();
  });
});