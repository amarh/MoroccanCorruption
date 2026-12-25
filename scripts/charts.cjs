const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '..');
const target = path.join(root, 'docs', 'assets');

async function main() {
  const data = JSON.parse(await fs.readFile(path.join(root, 'report', 'evidence.json'), 'utf8'));
  await fs.mkdir(target, { recursive: true });
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    const page = await browser.newPage();
    for (const lang of ['en', 'fr', 'ar']) {
      for (const chart of ['cpi', 'services', 'firms']) {
        const image = await page.evaluate(({ data, lang, chart }) => {
          const canvas = document.createElement('canvas');
          canvas.width = 1440;
          canvas.height = 605;
          const ctx = canvas.getContext('2d');
          ctx.scale(1.5, 1.5);
          ctx.fillStyle = '#fff';
          ctx.fillRect(0, 0, 960, 404);
          const ink = '#203336', line = '#1b685c', rule = '#d5e1df', accent = '#9e4935';
          const number = new Intl.NumberFormat(lang, { maximumFractionDigits: 1 });
          const text = (value, x, y, { align = 'center', size = 19, color = ink, bold = false, direction = 'ltr' } = {}) => {
            ctx.fillStyle = color;
            ctx.textAlign = align;
            ctx.direction = direction;
            ctx.font = (bold ? 'bold ' : '') + size + 'px Arial';
            ctx.fillText(value, x, y);
          };
          const stroke = (points, color, width = 1) => {
            ctx.strokeStyle = color;
            ctx.lineWidth = width;
            ctx.beginPath();
            points.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
            ctx.stroke();
          };
          if (chart === 'services') {
            const left = 235, top = 56, width = 660;
            for (const mark of [0, 10, 20, 30, 40, 50]) {
              const x = left + width * mark / 50;
              stroke([[x, 27], [x, 336]], rule);
              text(mark + '%', x, 369);
            }
            for (const [index, row] of data.services.entries()) {
              const [, value] = row;
              const y = top + index * 97;
              const label = row[{ en: 2, fr: 3, ar: 4 }[lang]];
              text(label, left - 16, y + 33, { align: 'right', bold: true, direction: lang === 'ar' ? 'rtl' : 'ltr' });
              ctx.fillStyle = line;
              ctx.fillRect(left, y, width * value / 50, 49);
              text(number.format(value) + '%', left + width * value / 50 + 12, y + 33, { align: 'left', bold: true });
            }
          } else {
            const isCpi = chart === 'cpi';
            const minYear = isCpi ? 2012 : 2007;
            const maxYear = isCpi ? 2025 : 2023;
            const minValue = isCpi ? 30 : 0;
            const maxValue = isCpi ? 50 : 45;
            const x = year => 79 + (year - minYear) * (810 / (maxYear - minYear));
            const y = value => 325 - (value - minValue) * (270 / (maxValue - minValue));
            const marks = isCpi ? [30,35,40,45,50] : [0,10,20,30,40];
            marks.forEach(value => {
              stroke([[79, y(value)], [889, y(value)]], rule);
              text(value + (isCpi ? '' : '%'), 62, y(value) + 7, { align: 'right' });
            });
            const series = isCpi ? data.cpi : data.firms;
            if (isCpi) stroke(series.map(([year, value]) => [x(year), y(value)]), line, 3.5);
            for (const [i, [year, value]] of series.entries()) {
              const cx = x(year), cy = y(value);
              if (!isCpi || i % 2 === 0 || year === 2025) text(year, cx, 361, { size: 17 });
              ctx.beginPath();
              ctx.arc(cx, cy, !isCpi && year === 2007 ? 8 : 6, 0, 2 * Math.PI);
              if (!isCpi && year === 2007) {
                ctx.strokeStyle = accent;
                ctx.lineWidth = 3;
                ctx.stroke();
              } else {
                ctx.fillStyle = line;
                ctx.fill();
              }
              if (!isCpi || [2012, 2018, 2024, 2025].includes(year)) {
                text(number.format(value) + (isCpi ? '' : '%'), cx, cy - 16, { bold: true });
              }
            }
          }
          return canvas.toDataURL('image/png').split(',')[1];
        }, { data, lang, chart });
        await fs.writeFile(path.join(target, `${lang}-${chart}.png`), Buffer.from(image, 'base64'));
      }
    }
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
