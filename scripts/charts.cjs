const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '..');
const target = path.join(root, 'docs', 'assets');

const overviewLabels = {
  en: {
    place: 'Morocco   /   1994–2025',
    cpi: 'A   Public-sector perceptions · CPI score',
    legacy: 'Original index /10', modern: 'Redesigned index /100', breakLabel: '2012 break',
    gapCpi: 'No CPI score', other: 'B   Public views · % of respondents',
    press: 'Press polls · more than 90%', arab: 'Arab Barometer · state institutions',
    paid: 'C   Reported payments · % within each survey group',
    early: '1998 press poll · gave for a right or favour',
    city: '2006 GCB · households in major cities',
    eight: '2013 GCB · eight services',
    gcb: '2015 / 2018 GCB · service users',
    adults: 'Afrobarometer · all adults',
    services: '2024 Afrobarometer · individual services',
    missing: 'Excluded or unavailable: 2008, 2010, 2025',
    empty: 'Blank years have no plotted observation.',
    reforms: 'Anti-corruption and public integrity milestones',
  },
  fr: {
    place: 'Maroc   /   1994–2025',
    cpi: 'A   Perceptions du secteur public · score IPC',
    legacy: 'IPC d’origine /10', modern: 'Nouvel IPC /100', breakLabel: 'Rupture en 2012',
    gapCpi: 'IPC manquant', other: 'B   Opinion publique · % des répondants',
    press: 'Sondages de presse · plus de 90 %', arab: 'Baromètre arabe · institutions de l’État',
    paid: 'C   Paiements déclarés · % dans chaque groupe enquêté',
    early: 'Presse 1998 · don pour un droit ou une faveur',
    city: 'BMC 2006 · ménages des grandes villes',
    eight: 'BMC 2013 · huit services',
    gcb: 'BMC 2015 / 2018 · usagers des services',
    adults: 'Afrobarometer · tous les adultes',
    services: 'Afrobarometer 2024 · par service',
    missing: 'Exclus ou indisponibles en 2008, 2010 et 2025',
    empty: 'Les années sans point restent sans observation.',
    reforms: 'Jalons de la lutte contre la corruption et de l’intégrité publique',
  },
  ar: {
    place: 'المغرب   /   \u20661994–2025\u2069',
    cpi: 'أ   مدركات الفساد في القطاع العام · درجة المؤشر',
    legacy: 'المؤشر الأصلي من 10', modern: 'المؤشر الجديد من 100', breakLabel: 'تغيّر المنهج في 2012',
    gapCpi: 'درجة غير متاحة', other: 'ب   الرأي العام · نسبة من المستجيبين',
    press: 'استطلاعات الصحافة · أكثر من 90%', arab: 'الباروميتر العربي · مؤسسات الدولة',
    paid: 'ج   المدفوعات المصرّح بها · النسبة داخل كل مجموعة',
    early: 'صحافة 1998 · تقديم شيء للحصول على حق أو امتياز',
    city: 'باروميتر الفساد 2006 · أسر المدن الرئيسية',
    eight: 'باروميتر الفساد 2013 · ثماني خدمات',
    gcb: 'باروميتر الفساد 2015 و2018 · مستخدمو الخدمات',
    adults: 'أفروباروميتر · جميع البالغين',
    services: 'أفروباروميتر 2024 · حسب الخدمة',
    missing: 'بيانات مستبعدة أو غير متاحة في 2008 و2010 و2025',
    empty: 'السنوات الخالية من النقاط بلا مشاهدة معروضة.',
    reforms: 'محطات في مكافحة الفساد وتعزيز النزاهة العامة',
  },
};

function renderOverview({ data, lang, labels, reforms }) {
  const canvas = document.createElement('canvas');
  canvas.width = 1500;
  canvas.height = 1590;
  const ctx = canvas.getContext('2d');
  ctx.scale(1.5, 1.5);
  const rtl = lang === 'ar';
  const ink = '#203336', muted = '#4c5f60', grid = '#dae5e3';
  const legacy = '#536b80', modern = '#176355', amber = '#9e4935', violet = '#695283', blue = '#245a8b';
  const decimal = new Intl.NumberFormat(lang === 'fr' ? 'fr' : 'en', { maximumFractionDigits: 1 });
  const left = 65, right = 935;
  const x = year => left + (year - 1994) * (right - left) / 31;
  const split = x(2011.5);
  const y = (top, bottom, max) => value => bottom - value * (bottom - top) / max;
  const early = data.early_context;
  const recent = data.recent_context;
  const lookup = (rows, indicator, year) => rows.find(row => row[0] === indicator && row[1] === year)[2];
  const text = (value, xx, yy, opts = {}) => {
    const { size = 19, color = ink, weight = 400, align = 'center', direction = 'ltr' } = opts;
    ctx.direction = direction;
    ctx.font = `${weight} ${size}px Arial`;
    ctx.textAlign = align;
    ctx.fillStyle = color;
    ctx.fillText(value, xx, yy);
  };
  const stroke = (points, color, width = 1, dash = []) => {
    ctx.beginPath();
    ctx.setLineDash(dash);
    points.forEach(([xx, yy], i) => i ? ctx.lineTo(xx, yy) : ctx.moveTo(xx, yy));
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.stroke();
    ctx.setLineDash([]);
  };
  const marker = (shape, xx, yy, color, radius = 6) => {
    if (shape === 'cross') {
      stroke([[xx-radius, yy-radius], [xx+radius, yy+radius]], color, 2);
      stroke([[xx-radius, yy+radius], [xx+radius, yy-radius]], color, 2);
      return;
    }
    ctx.beginPath();
    if (shape === 'dot' || shape === 'open') {
      ctx.arc(xx, yy, radius, 0, 2*Math.PI);
    } else {
      const vertices = shape === 'square' ? [[-1,-1],[1,-1],[1,1],[-1,1]]
        : shape === 'diamond' ? [[0,-1],[1,0],[0,1],[-1,0]]
        : [[0,-1],[1,1],[-1,1]];
      vertices.forEach(([dx, dy], i) => i ? ctx.lineTo(xx+dx*radius, yy+dy*radius) : ctx.moveTo(xx+dx*radius, yy+dy*radius));
      ctx.closePath();
    }
    ctx.fillStyle = shape === 'open' ? '#fff' : color;
    ctx.fill();
    if (shape === 'open') {
      ctx.lineWidth = 2;
      ctx.strokeStyle = color;
      ctx.stroke();
    }
  };
  const local = (label, xx, yy, opts = {}) => text(label, xx, yy, { direction: rtl ? 'rtl' : 'ltr', ...opts });
  const heading = (label, yy) => local(label, rtl ? right : left, yy, { size: 24, weight: 700, align: rtl ? 'right' : 'left' });
  const keys = (items, yy, columns) => {
    const colWidth = (right-left)/columns;
    items.forEach(([symbol, label, color], i) => {
      const col = i % columns;
      const xx = rtl ? right - col*colWidth : left + col*colWidth;
      const rowY = yy + 27*Math.floor(i/columns);
      marker(symbol, xx + (rtl ? -7 : 7), rowY-6, color, 5);
      local(label, xx+(rtl ? -20 : 20), rowY, { align: rtl ? 'right' : 'left', size: 18 });
    });
  };
  const gridLines = (top, bottom, scale, ticks, isCpi = false) => {
    for (const tick of ticks) {
      const yy = scale(tick);
      stroke([[left, yy], [right, yy]], grid);
      text(isCpi ? tick / 10 : tick + '%', left-10, yy+6, { align: 'right', size: 17, color: muted });
      if (isCpi) text(tick, right+10, yy+6, { align: 'left', size: 17, color: muted });
    }
    for (const year of [1994,1998,2002,2006,2010,2014,2018,2022,2025]) {
      stroke([[x(year),top],[x(year),bottom]], grid);
    }
  };
  const addPoint = (year, value, scale, symbol, color, label, offset = 0) => {
    const cx = x(year), cy = scale(value);
    marker(symbol, cx, cy, color);
    if (label) text(label, cx+offset, cy-11, { size: 17, weight: 700, color });
  };
  ctx.fillStyle = '#fff';
  ctx.fillRect(0, 0, 1000, 1060);
  local(labels.place, rtl ? right : left, 32, { size: 20, color: muted, align: rtl ? 'right' : 'left', weight: 700 });
  const reformColor = '#394779';
  ctx.fillStyle = '#f1f3fa';
  ctx.fillRect(left-14, 47, right-left+28, 204);
  heading(labels.reforms, 75);
  stroke([[left, 109], [right, 109]], '#a5aec9', 2);
  for (const [index, [year, label]] of reforms.entries()) {
    const number = index+1;
    marker('dot', x(year), 109, reformColor, 11.5);
    text(number, x(year), 114, { size: 13, weight: 700, color: '#fff' });
    const col = index % 3;
    const rowY = 139+31*Math.floor(index/3);
    const edge = rtl ? right-col*290 : left+col*290;
    const sign = rtl ? -1 : 1;
    marker('dot', edge+sign*9, rowY-5, reformColor, 9);
    text(number, edge+sign*9, rowY-1, { size: 11, weight: 700, color: '#fff' });
    const align = rtl ? 'right' : 'left';
    text(year, edge+sign*24, rowY, { size: 15, weight: 700, align, color: reformColor });
    const lines = [''];
    ctx.font = '400 15px Arial';
    for (const word of label.split(' ')) {
      const line = [lines.at(-1), word].filter(Boolean).join(' ');
      if (ctx.measureText(line).width > 215 && lines.at(-1)) lines.push(word);
      else lines[lines.length-1] = line;
    }
    lines.forEach((line, row) => local(line, edge+sign*66, rowY+14*row, { size: 15, align }));
  }
  ctx.translate(0, 220);
  heading(labels.cpi, 66);
  local(labels.legacy, (left+split)/2, 96, { size: 19, weight: 700, color: legacy });
  local(labels.modern, (right+split)/2, 96, { size: 19, weight: 700, color: modern });
  const cpiY = y(115, 232, 100);
  gridLines(115, 232, cpiY, [0,50,100], true);
  const original = [...data.legacy_cpi.map(([year, score]) => [year,score]), ...data.period_cpi];
  for (const [year, score] of original) {
    if (score !== null) addPoint(year, score*10, cpiY, 'open', legacy,
      [1998,2000,2011].includes(year) ? decimal.format(score) : '', year === 2011 ? -9 : 0);
  }
  stroke(data.cpi.map(([year, score]) => [x(year), cpiY(score)]), modern, 2.5);
  for (const [year, score] of data.cpi) {
    addPoint(year, score, cpiY, 'dot', modern,
      [2012,2018,2025].includes(year) ? decimal.format(score) : '', year === 2025 ? -16 : 0);
  }
  stroke([[split,106],[split,232]], amber, 2, [5,5]);
  local(labels.breakLabel, split, 255, { color: amber, size: 17, weight: 700 });
  ctx.fillStyle = '#eef2f5';
  ctx.fillRect(x(1994.65), 116, x(1997.35)-x(1994.65), 115);
  marker('cross', x(2001), 232, muted, 5);
  local(labels.gapCpi, x(1996), 255, { color: muted, size: 17 });
  local('2001', x(2001), 255, { color: muted, size: 17 });

  heading(labels.other, 293);
  const viewY = y(317, 433, 100);
  gridLines(317, 433, viewY, [0,50,100]);
  for (const year of [1994,1998]) {
    const lowerBound = lookup(early, 'press_poll_widespread_lower_bound', year);
    addPoint(year, lowerBound, viewY, 'triangle', amber, '', 0);
  }
  const perceptions = [
    [2018, lookup(data.context,'arabbarometer_prevalence',2018)],
    [2022, lookup(data.context,'arabbarometer_prevalence',2022)],
    [2023.96, lookup(recent,'arabbarometer_prevalence','2023–2024')],
    [2025, lookup(recent,'arabbarometer_prevalence',2025)],
  ];
  perceptions.forEach(([year,value]) => addPoint(year,value,viewY,'dot',modern,value+'%'));
  keys([['triangle',labels.press,amber],['dot',labels.arab,modern]], 462, 2);

  heading(labels.paid, 504);
  const payY = y(523, 678, 70);
  gridLines(523, 678, payY, [0,20,40,60]);
  const payments = [
    ['open', legacy, [[1998, lookup(early,'press_poll_gave_for_entitlement',1998)], [1998, lookup(early,'press_poll_gave_for_favour',1998)]]],
    ['diamond', amber, [[2006, lookup(data.period_context,'gcb_household_bribery',2006)]]],
    ['triangle', violet, [[2013, lookup(recent,'gcb_service_bribery_eight_services','2013 edition')]]],
    ['dot', blue, [2015,2018].map(year => [year,lookup(recent,'gcb_service_bribery',year)])],
    ['square', modern, [2018,2021].map(year => [year,lookup(recent,'afro_any_covered_service_bribery_all_respondents',year)])],
  ];
  for (const [symbol,color,points] of payments) {
    for (const [year,value] of points) {
      const away = year === 2018 ? (symbol === 'square' ? 22 : -16) : 0;
      addPoint(year,value,payY,symbol,color,decimal.format(value)+'%',away);
    }
  }
  const serviceX = x(2024);
  for (const [i,[,value]] of data.services.entries()) {
    const cy = payY(value);
    const offset = [-14, 0, 8][i];
    marker('triangle',serviceX,cy,ink,2.8);
    stroke([[serviceX+4,cy],[serviceX+13,cy+offset]],muted);
    text(value+'%',serviceX+16,cy+offset+5,{ size: 16, align: 'left', weight: 700 });
  }
  for (const year of [2008,2010,2025]) marker('cross',x(year),678,muted,5);
  for (const year of [1994,1998,2002,2006,2010,2014,2018,2022,2025]) text(year,x(year),701,{ size: 17 });
  keys([
    ['open',labels.early,legacy], ['diamond',labels.city,amber],
    ['triangle',labels.eight,violet], ['dot',labels.gcb,blue],
    ['square',labels.adults,modern], ['triangle',labels.services,ink],
  ], 731, 2);
  keys([['cross',labels.missing,muted]], 814, 1);
  local(labels.empty, rtl ? left : right, 814, { color: muted, size: 17, align: rtl ? 'left' : 'right' });
  return canvas.toDataURL('image/png').split(',')[1];
}

async function main() {
  const data = JSON.parse(await fs.readFile(path.join(root, 'report', 'evidence.json'), 'utf8'));
  const reforms = JSON.parse(await fs.readFile(path.join(root, 'report', 'reforms.json'), 'utf8'));
  await fs.mkdir(target, { recursive: true });
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    const page = await browser.newPage();
    for (const [index, lang] of ['en', 'fr', 'ar'].entries()) {
      const localizedReforms = reforms.map(row => [row[0], row[index+1]]);
      const overview = await page.evaluate(renderOverview, {
        data, lang, labels: overviewLabels[lang], reforms: localizedReforms,
      });
      await fs.writeFile(path.join(target, `${lang}-overview.png`), Buffer.from(overview, 'base64'));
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
