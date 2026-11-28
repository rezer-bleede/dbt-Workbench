import { test, expect } from '@playwright/test';

test('Sidebar stays fixed while main content scrolls', async ({ page }) => {
  await page.goto('/');

  const sidebar = page.getByTestId('sidebar');
  // The scroll container is the <main> element; getByTestId('main-content')
  // resolves to an inner div that never scrolls.
  const main = page.locator('main#main-content');

  await expect(sidebar).toBeVisible();
  await expect(main).toBeVisible();

  await page.waitForFunction(() => {
    const el = document.querySelector('main#main-content') as HTMLElement | null;
    if (!el) return false;
    el.style.setProperty('height', '300px', 'important');
    el.style.setProperty('max-height', '300px', 'important');
    el.style.setProperty('overflow-y', 'auto', 'important');
    if (!el.querySelector('[data-e2e-spacer]')) {
      const spacer = document.createElement('div');
      spacer.setAttribute('data-e2e-spacer', '');
      spacer.style.height = '2000px';
      el.appendChild(spacer);
    }
    return el.scrollHeight > el.clientHeight;
  });

  const initialBox = await sidebar.boundingBox();
  await main.evaluate((el) => {
    el.scrollTop = el.scrollHeight;
  });

  await expect.poll(async () => main.evaluate((el) => el.scrollTop)).toBeGreaterThan(0);

  const afterBox = await sidebar.boundingBox();

  expect(initialBox).not.toBeNull();
  expect(afterBox).not.toBeNull();
  expect(afterBox?.y).toBeCloseTo(initialBox?.y ?? 0, 1);
});
