// Optional browser regression check. Pass the generated Cohort-Diff.html path.
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

async function inspect(browser, width) {
  const page = await browser.newPage({ offline: true, viewport: { width, height: 900 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.setDefaultTimeout(5000);
  await page.goto(pathToFileURL(process.argv[2]).href);
  const search = page.getByRole('searchbox');
  const result = page.locator('#rows td:last-child');
  await search.fill('1201');
  assert.equal(await result.innerText(), 'Outside window');
  assert.equal(await result.evaluate(el => getComputedStyle(el).color),
    await page.locator('#range').evaluate(el => getComputedStyle(el).color));

  // Keep the same user in view while adding day 29 to the warehouse window.
  await page.selectOption('#window', { index: 1 });
  assert.equal(await search.inputValue(), '1201');
  assert.equal(await result.innerText(), 'Warehouse only');
  await page.locator('#all').press('Space');
  await search.fill('1');
  await page.selectOption('#window', { index: 2 });
  assert.equal(await search.inputValue(), '1');
  assert.equal(await page.locator('#all').getAttribute('aria-pressed'), 'true');
  assert.equal(await result.innerText(), 'Dashboard only');
  await page.locator('#activity').press('Space');
  assert.equal(await result.innerText(), 'Both');

  await page.locator('#reset').press('Enter');
  assert.equal(await search.inputValue(), '');
  await page.locator('#try').press('Enter');
  assert.deepEqual(await result.allTextContents(), ['Warehouse only', 'Dashboard only']);
  const table = page.getByRole('table');
  assert.equal(await table.getByRole('columnheader').count(), 5);
  assert.equal(await table.getByRole('row').count(), 3);
  assert.equal(await table.getByRole('cell').count(), 10);
  assert.deepEqual(errors, []);
  await page.close();
}

async function run() {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    for (const width of [1440, 390, 320]) await inspect(browser, width);
  } finally {
    await browser.close();
  }
}

run().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
