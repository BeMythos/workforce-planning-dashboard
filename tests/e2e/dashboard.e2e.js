const { chromium } = require("playwright");
const BASE = process.env.BASE_URL || "http://localhost:8501";
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1440, height: 1800 } });
  await p.goto(`${BASE}/usability`, { waitUntil: 'networkidle' });
  await p.waitForSelector('.hero');
  await p.getByLabel('Teilnehmer-Kürzel (z. B. P01)').fill('E2E');
  for (let i = 1; i <= 10; i++) {
    const v = i % 2 ? '4' : '2';
    const group = p.getByTestId('stRadio').filter({ hasText: `${i}. ` }).last();
    await group.locator('label').filter({ hasText: new RegExp(`^${v}$`) }).click();
  }
  await p.getByRole('button', { name: /Antworten speichern/ }).click();
  await p.waitForSelector('text=Vielen Dank', { timeout: 20000 });
  console.log(await p.locator('[data-testid=stAlertContentSuccess]').innerText());
  // switch scenario + language and check for exceptions on every page
  await p.goto(`${BASE}/`, { waitUntil: 'networkidle' });
  await p.waitForSelector('.hero');
  await p.getByTestId('stSidebarUserContent').getByText('Fachkräftemangel').click();
  await p.waitForTimeout(2500);
  await p.getByTestId('stSidebarUserContent').getByText('English').click();
  await p.waitForTimeout(2500);
  for (const name of ['Retirements', 'Workload', 'Skills', 'Compare scenarios', 'Model and ethics', 'Overview']) {
    await p.getByRole('link', { name }).click();
    await p.waitForTimeout(2500);
    console.log(name, 'exceptions', await p.locator('[data-testid=stException]').count(),
      (await p.locator('.hero').innerText()).split('\n').pop());
  }
  await b.close();
})();
