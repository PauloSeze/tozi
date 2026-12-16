// Converte o painel HTML em PDF A4 (Chromium sem janela). Uso: node gerar_pdf.js <entrada.html> <saida.pdf>
const path = require('path');
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require(path.join(process.env.PLAYWRIGHT_DIR || '', 'playwright'))); }
(async () => {
  const [entrada, saida] = process.argv.slice(2);
  if (!entrada || !saida) { console.error('uso: node gerar_pdf.js <entrada.html> <saida.pdf>'); process.exit(2); }
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + path.resolve(entrada), { waitUntil: 'load' });
  await page.pdf({ path: path.resolve(saida), format: 'A4', margin: { top: '15mm', bottom: '15mm', left: '12mm', right: '12mm' }, printBackground: true });
  await browser.close();
  console.log('PDF gerado: ' + path.resolve(saida));
})();
