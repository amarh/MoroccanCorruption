import csv
import json
import re
from html import escape
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement
from docx.oxml.ns import nsmap, qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
ASSETS = DOCS / 'assets'
AUTHOR = 'Amar Hammouche'
SOURCES = json.loads((ROOT / 'report/sources.json').read_text(encoding='utf-8'))
DATA = json.loads((ROOT / 'report/evidence.json').read_text(encoding='utf-8'))
REFORMS = json.loads((ROOT / 'report/reforms.json').read_text(encoding='utf-8'))
REFORM_WINDOWS = json.loads((ROOT / 'report/reform-comparisons.json').read_text(encoding='utf-8'))
REFORM_COPY = json.loads((ROOT / 'report/reform-comparison-copy.json').read_text(encoding='utf-8'))
NUMBERS = {key: number for number, key in enumerate(SOURCES, 1)}
ROUTES = {'fr': '', 'ar': 'ar/', 'en': 'en/'}
LANG_NAMES = {'fr': 'Français', 'ar': 'العربية', 'en': 'English'}
SECTIONS = ('summary', 'introduction', 'methods', 'before-2000', '2000-2012', 'history', 'society', 'political-economy', 'recommendations', 'conclusion')
SOURCE_RE = re.compile(r'\s*\[@([a-z]+)\]')
COPY = {
    'fr': {
        'contents': 'Sommaire', 'data': 'Données du graphique', 'csv': 'Données (CSV)',
        'sources': 'Sources', 'annex': 'Annexe statistique', 'year': 'Année', 'score': 'Valeur',
        'pdf': 'Télécharger le PDF', 'word': 'Télécharger le document Word', 'scope': 'Première édition. Synthèse historique et indicateurs jusqu’en 2025.',
        'legacy': ('Premiers scores du Maroc dans l’IPC', ('Année', 'Score sur 10', 'Rang / pays', 'Sources'), 'Non couvert'),
        'period': ('Indicateurs de 2000 à 2012', ('Année', 'Score IPC', 'Paiement GCB¹', 'Saisines pénales²')),
        'period_note': '¹ Paiement déclaré par le ménage, Baromètre mondial de la corruption. Ligne 2009 selon l’édition du Baromètre, terrain en 2008. ² Affaires transmises au ministre de la Justice par le parquet de la Cour des comptes.',
        'recent': ('Saisines pénales relevées dans les rapports de la Cour des comptes', ('Période', 'Affaires', 'Destinataire ou limite')),
        'recent_labels': {'gap': 'Total annuel non extrait', 'ministry': 'Ministre de la Justice', 'transition': 'Ministre de la Justice, avant le changement de procédure', 'prosecution': 'Présidence du ministère public', 'window': 'Présidence du ministère public, période chevauchante'},
        'recent_note': 'Un tiret signale un total annuel manquant dans les données extraites. Les mois sont indiqués au format AAAA-MM.',
        'overview': ('Perceptions de la corruption et paiements de pots-de-vin déclarés au Maroc, 1994–2025',
                     'Les sondages de presse de 1994 et 1998 ne donnent qu’un seuil supérieur à 90 %. Les réponses sur les dons en 1998 n’ont pas de période de référence vérifiée. Le bilan de 2019 du BMC utilise les entretiens de mai 2018 au Maroc. Les trois points de 2024 concernent la police (39 %), les soins publics (37 %) et les documents administratifs (28 %), chacun parmi ses usagers. Les exclusions de 2008 et 2010 et l’absence de mesure comparable en 2025 sont signalées. Pour l’IPC, une note plus élevée correspond à une meilleure perception.',
                     'Trois panneaux sur un axe chronologique commun. La rupture de l’IPC en 2012 sépare les échelles sur 10 et sur 100. Les points d’opinion et de paiement sont présentés selon leur enquête. Les croix signalent les observations manquantes.'),
        'reform_note': 'La frise numérotée indique les principaux jalons institutionnels, juridiques et stratégiques. En 2007, le Maroc a ratifié la convention des Nations unies, créé l’Instance centrale de prévention de la corruption (ICPC) et adopté un décret sur les marchés publics. Les dates situent ces mesures dans le temps et ne permettent pas d’en déduire leurs effets.',
        'charts': {
            'cpi': ('Indice de perception de la corruption, 2012–2025', 'Échelle de 0 à 100. Un score plus élevé indique une meilleure perception du secteur public. Axe de 30 à 50.', ['cpiarchive', 'cpi']),
            'services': ('Paiements de pots-de-vin déclarés par service, 2024', 'Part des personnes en contact avec chaque service qui déclarent avoir payé un pot-de-vin dans les douze mois précédents.', ['afro', 'afrofield']),
            'firms': ('Demandes de pots-de-vin auprès des entreprises', 'Part des établissements confrontés à au moins une demande lors des transactions couvertes. Le point creux de 2007 signale une comparabilité incertaine.', ['wbi', 'wbes']),
        },
    },
    'ar': {
        'contents': 'المحتويات', 'data': 'بيانات الرسم', 'csv': 'البيانات بصيغة CSV',
        'sources': 'المصادر', 'annex': 'الملحق الإحصائي', 'year': 'السنة', 'score': 'القيمة',
        'pdf': 'تنزيل PDF', 'word': 'تنزيل مستند Word', 'scope': 'الطبعة الأولى. دراسة تاريخية ومؤشرات حتى عام 2025.',
        'legacy': ('أولى درجات المغرب في مؤشر مدركات الفساد', ('السنة', 'الدرجة من 10', 'الرتبة / البلدان', 'المصادر'), 'غير مشمول'),
        'period': ('مؤشرات مختارة من 2000 إلى 2012', ('السنة', 'درجة المؤشر', 'دفع الرشوة¹', 'الإحالات الجنائية²')),
        'period_note': '¹ مدفوعات الأسر المصرّح بها في البارومتر العالمي للفساد. يشير صف 2009 إلى سنة الإصدار، والعمل الميداني أُجري في 2008. ² القضايا التي أحالتها النيابة العامة لدى المجلس الأعلى للحسابات على وزير العدل.',
        'recent': ('الإحالات الجنائية الواردة في تقارير المجلس الأعلى للحسابات', ('الفترة', 'القضايا', 'جهة الإحالة أو قيد المقارنة')),
        'recent_labels': {'gap': 'المجموع السنوي غير مستخرج', 'ministry': 'وزير العدل', 'transition': 'وزير العدل، قبل تغيير المسطرة', 'prosecution': 'رئاسة النيابة العامة', 'window': 'رئاسة النيابة العامة، فترة متداخلة'},
        'recent_note': 'تشير الشرطة إلى مجموع سنوي مفقود في البيانات المستخرجة. تُعرض الأشهر بصيغة السنة ثم الشهر.',
        'overview': ('مدركات الفساد ومدفوعات الرشوة المصرّح بها في المغرب من 1994 إلى 2025',
                     'تحدد استطلاعات الصحافة في 1994 و1998 عتبة تتجاوز 90% دون نسبة دقيقة. ولم تُتحقق الفترة المرجعية لإجابات 1998 بشأن تقديم شيء للحصول على حق أو امتياز. ويستند إصدار 2019 من باروميتر الفساد إلى مقابلات مايو 2018 في المغرب. وتمثل نقاط 2024 مستخدمي كل خدمة على حدة: الشرطة (39%)، والرعاية الصحية العمومية (37%)، والوثائق الإدارية (28%). ويشير الرسم إلى الاستبعاد في 2008 و2010 وغياب قياس قابل للمقارنة في 2025. وتشير الدرجة الأعلى في مؤشر المدركات إلى تصور أفضل للنزاهة.',
                     'ثلاث لوحات على محور زمني مشترك. يفصل تغيير منهج المؤشر عام 2012 بين مقياسين من 10 ومن 100. وتُعرض نتائج الآراء والمدفوعات بحسب المسح. وتشير علامات التقاطع إلى مشاهدات مفقودة.'),
        'reform_note': 'يعرض الشريط المرقّم أبرز المحطات المؤسسية والقانونية والاستراتيجية. وفي 2007 صادق المغرب على اتفاقية الأمم المتحدة لمكافحة الفساد، وأحدث الهيئة المركزية للوقاية من الرشوة، واعتمد مرسوماً للصفقات العمومية. ويبيّن ترتيب المحطات توقيتها ولا يكفي لتحديد آثارها.',
        'charts': {
            'cpi': ('مؤشر مدركات الفساد من 2012 إلى 2025', 'المقياس من صفر إلى مئة. وتشير الدرجة الأعلى إلى صورة أفضل عن نزاهة القطاع العام. المحور من 30 إلى 50.', ['cpiarchive', 'cpi']),
            'services': ('مدفوعات الرشوة المصرّح بها حسب الخدمة في 2024', 'نسبة من أفادوا بدفع رشوة من بين من تعاملوا مع كل خدمة خلال الاثني عشر شهراً السابقة.', ['afro', 'afrofield']),
            'firms': ('طلبات الرشوة لدى المنشآت', 'نسبة المنشآت التي واجهت طلباً واحداً على الأقل في المعاملات المشمولة. وتشير النقطة المجوفة لعام 2007 إلى محدودية المقارنة.', ['wbi', 'wbes']),
        },
    },
    'en': {
        'contents': 'Contents', 'data': 'Chart data', 'csv': 'Data (CSV)',
        'sources': 'Sources', 'annex': 'Statistical appendix', 'year': 'Year', 'score': 'Value',
        'pdf': 'Download PDF', 'word': 'Download Word report', 'scope': 'First edition. Historical analysis and indicators through 2025.',
        'legacy': ('Morocco’s first CPI scores', ('Year', 'Score out of 10', 'Rank / countries', 'Sources'), 'No coverage'),
        'period': ('Selected indicators, 2000–2012', ('Year', 'CPI score', 'GCB bribe payment¹', 'Criminal referrals²')),
        'period_note': '¹ Reported household payments in the Global Corruption Barometer. The 2009 row refers to the edition year, with fieldwork in 2008. ² Cases sent to the Minister of Justice by the prosecutor at the Court of Accounts.',
        'recent': ('Criminal referrals in the Court of Accounts reports', ('Period', 'Cases', 'Recipient or limit')),
        'recent_labels': {'gap': 'Annual total not extracted', 'ministry': 'Minister of Justice', 'transition': 'Minister of Justice, before the procedure changed', 'prosecution': 'Presidency of the Public Prosecution', 'window': 'Presidency of the Public Prosecution, overlapping window'},
        'recent_note': 'A dash marks a missing annual total in the extracted data. Months use YYYY-MM format.',
        'overview': ('Corruption perceptions and reported bribe payments in Morocco, 1994–2025',
                     'The 1994 and 1998 press polls give only a lower bound of 90%. The 1998 questions about giving for a right or favour have no verified recall period. Morocco’s result in the 2019 GCB used May 2018 interviews. The three 2024 points are police (39%), public health care (37%) and government documents (28%), each among users of that service. The crosses flag excluded results in 2008 and 2010 and the absence of a comparable 2025 payment observation. A higher CPI score indicates a cleaner perceived public sector.',
                     'Three panels share a timeline. The 2012 CPI break separates the original 0–10 and redesigned 0–100 scales. Public views and reported payments are shown by survey. Crosses mark missing observations.'),
        'reform_note': 'The numbered timeline marks major institutional, legal and policy milestones. In 2007, Morocco ratified the UN Convention against Corruption, created the Central Authority for Corruption Prevention (ICPC) and adopted a procurement decree. The dates show when these changes occurred. Their effects cannot be inferred from the figure.',
        'charts': {
            'cpi': ('Corruption Perceptions Index, 2012–2025', 'Scale of 0 to 100. A higher score indicates a cleaner perceived public sector. The axis spans 30 to 50.', ['cpiarchive', 'cpi']),
            'services': ('Reported bribe payments by service, 2024', 'Share of respondents who had contact with each service and reported paying a bribe in the preceding 12 months.', ['afro', 'afrofield']),
            'firms': ('Bribe requests reported by businesses', 'Share of establishments experiencing at least one request in the covered transactions. The open 2007 marker flags uncertain comparability.', ['wbi', 'wbes']),
        },
    },
}
OVERVIEW_REFS = ['earlypolls', 'legacycpi', 'periodcpi', 'cpimethod', 'cpi', 'earlygcbfigure',
                 'urbanbarometer', 'contactgap', 'gcbfirst', 'gcbtrend', 'gcbdates', 'afrosdg', 'arabnine', 'afro']
REFORM_REFS = list(dict.fromkeys(key for row in REFORMS for key in row[-1]))
COMPARISON_FIGURE = {
    'en': (
        'Changes in perceptions and reported bribery around 12 reforms',
        'Bars show the later reading minus the earlier reading. The CPI uses index points. The survey panels use percentage points. Crosses flag missing or excluded observations, and diamonds flag comparability or timing breaks. The table lists the underlying readings and reasons for exclusion.',
        'The largest CPI change is +6 points around the 2017 commission decree. The only comparable bribery change is −17 percentage points around the 2015 strategy. Seven reforms have CPI comparisons and three have public-opinion comparisons. The table that follows gives the details.',
    ),
    'fr': (
        'Évolution des perceptions et des paiements déclarés autour de 12 réformes',
        'Les barres indiquent l’observation postérieure moins l’observation antérieure. L’IPC est exprimé en points d’indice et les enquêtes en points de pourcentage. Les croix signalent les observations manquantes ou écartées. Les losanges signalent les ruptures de comparabilité ou les chevauchements de périodes. Le tableau détaille les valeurs et les motifs d’exclusion.',
        'La plus forte variation de l’IPC est une hausse de 6 points autour du décret de 2017 sur la commission. La seule variation comparable des paiements est une baisse de 17 points de pourcentage autour de la stratégie de 2015. Sept réformes ont une comparaison IPC et trois une comparaison d’opinion publique. Le tableau qui suit donne le détail.',
    ),
    'ar': (
        'تغيّر مدركات الفساد ومدفوعات الرشوة حول 12 محطة إصلاحية',
        'تبيّن الأشرطة الفرق بين القياس اللاحق والسابق. ويُعرض تغيّر مؤشر المدركات بنقاط المؤشر وتغيّر نسب المسوح بالنقاط المئوية. وتشير علامات التقاطع إلى قياسات مفقودة أو مستبعَدة، وتشير الأشكال المعيّنة إلى انقطاع في قابلية المقارنة أو تداخل زمني. ويفصّل الجدول القيم وأسباب الاستبعاد.',
        'أكبر تغير في المؤشر هو ارتفاع بست نقاط حول مرسوم اللجنة في 2017. والتغير الوحيد القابل للمقارنة في المدفوعات هو انخفاض بسبع عشرة نقطة مئوية حول استراتيجية 2015. وتتوافر مقارنات للمؤشر حول سبع محطات، ومقارنات للرأي العام حول ثلاث منها. وترد التفاصيل في الجدول التالي.',
    ),
}


def overview_copy(lang):
    caption, note, alt = COPY[lang]['overview']
    label_index = ('en', 'fr', 'ar').index(lang) + 1
    milestones = ' '.join(f'{row[0]}, {row[label_index]}.' for row in REFORMS)
    return caption, note, f'{alt} {milestones}'


def content(lang):
    title, subtitle, *body = (ROOT / 'report' / f'{lang}.md').read_text(encoding='utf-8').splitlines()
    sections = []
    for line in filter(None, body):
        if line.startswith('## '):
            sections.append((line[3:], []))
        else:
            sections[-1][1].append(line)
    assert len(sections) == len(SECTIONS)
    return title[2:], subtitle, sections


def chart_rows(key, lang):
    if key == 'reform_comparison':
        copy = REFORM_COPY[lang]
        label_index = ('en', 'fr', 'ar').index(lang) + 1
        cpi = dict(DATA['cpi'])
        opinion = {period: value for metric, period, value, *_ in DATA['context'] + DATA['recent_context']
                   if metric == 'arabbarometer_prevalence'}
        payments = {period: value for metric, period, value, *_ in DATA['recent_context']
                    if metric == 'gcb_service_bribery'}
        rows = []
        assert set(REFORM_WINDOWS) == {str(row[0]) for row in REFORMS}
        for reform in REFORMS:
            year, label = reform[0], reform[label_index]
            cells = [f'{year} · {label}']
            for index, (window, series) in enumerate(zip(REFORM_WINDOWS[str(year)], (cpi, opinion, payments), strict=True)):
                if isinstance(window, str):
                    cells.append(f'— {copy["flags"][window]}')
                    continue
                before, after = window
                first, last = series[before], series[after]
                delta = f'{last-first:+d}'.replace('-', '−')
                unit = (' %' if lang == 'fr' else '%') if index else ''
                period = f'{before} → {after}'
                values = f'{first}{unit} → {last}{unit} ({delta})'
                if lang == 'ar':
                    period, values = f'\u2066{period}\u2069', f'\u2066{values}\u2069'
                cells.append(f'{period}\n{values}' + (f' {copy["pp"]}' if index else ''))
            rows.append(cells)
        return copy['headers'], rows
    if key == 'recent':
        _, headers = COPY[lang]['recent']
        labels = COPY[lang]['recent_labels']
        rows = [(period, str(count) if count is not None else '—', labels[scope])
                for period, count, scope, _ in DATA['recent_referrals']]
        return headers, rows
    if key == 'legacy':
        _, headers, gap = COPY[lang]['legacy']
        rows = [('1995–1997', gap, '—', '—')]
        for year, score, rank, total, count, _, _ in DATA['legacy_cpi']:
            value = f'{score:.1f}'.replace('.', ',') if lang == 'fr' else f'{score:.1f}'
            rows.append((year, value, f'{rank}/{total}', str(count)))
        return headers, rows
    if key == 'period':
        _, headers = COPY[lang]['period']
        referrals = {year: count for year, count, _ in DATA['period_referrals'] if count is not None}
        payment = next(value for name, year, value, *_ in DATA['period_context']
                       if name == 'gcb_household_bribery' and year == 2006)
        rows = []
        for year, score in DATA['period_cpi']:
            value = f'{score:.1f}/10' if score is not None else '—'
            if lang == 'fr':
                value = value.replace('.', ',')
            rate = (f'{payment} %' if lang == 'fr' else f'{payment}%') if year == 2006 else '—'
            rows.append((year, value, rate, str(referrals.get(year, '—'))))
        rows.append((2012, f'{dict(DATA["cpi"])[2012]}/100', '—', str(referrals[2012])))
        return headers, rows
    if key == 'services':
        name = {'fr': 'Service', 'ar': 'الخدمة', 'en': 'Service'}[lang]
        index = {'en': 2, 'fr': 3, 'ar': 4}[lang]
        return [name, '%'], [(row[index], f'{row[1]}%') for row in DATA[key]]
    values = [(year, str(score) if key == 'cpi' else f'{score:.1f}%') for year, score in DATA[key]]
    if lang == 'fr':
        values = [(year, value.replace('.', ',').replace('%', ' %')) for year, value in values]
    return [COPY[lang]['year'], COPY[lang]['score']], values


def web_refs(keys):
    numbers = ''.join(f'<a href="#s-{key}">{NUMBERS[key]}</a>' for key in keys)
    return f' <sup class="refs">{numbers}</sup>' if keys else ''


def web_body(value):
    keys = SOURCE_RE.findall(value)
    plain = escape(SOURCE_RE.sub('', value))
    return re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', plain) + web_refs(keys)


def historical_table_refs(key):
    if key == 'reform_comparison':
        return ['cpiarchive', 'cpimethod', 'arab', 'arabeight', 'gcbtrend']
    if key == 'legacy':
        return [row[-1] for row in DATA['legacy_cpi']]
    if key == 'recent':
        return list(dict.fromkeys(source for _, _, _, source in DATA['recent_referrals'] if source))
    return ['periodcpi', 'cpirst', 'earlygcbfigure',
            *[source for _, _, source in DATA['period_referrals'] if source]]


def web_table(key, lang):
    headers, rows = chart_rows(key, lang)
    head = ''.join(f'<th scope="col">{escape(header)}</th>' for header in headers)
    body = ''.join(
        f'<tr><th scope="row"><bdi>{escape(str(label))}</bdi></th>'
        + ''.join('<td>' + '<br>'.join(f'<bdi>{escape(line)}</bdi>' for line in value.splitlines()) + '</td>'
                  for value in values) + '</tr>'
        for label, *values in rows
    )
    return f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def write_web(lang, title, subtitle, sections):
    copy = COPY[lang]
    route = ROUTES[lang]
    base = '../' if route else ''
    direction = 'rtl' if lang == 'ar' else 'ltr'
    current = ' aria-current="page"'
    language_links = ''.join(f'<a href="{base}{target or "./"}" lang="{key}"'
                             f'{current if key == lang else ""}>{LANG_NAMES[key]}</a>'
                             for key, target in ROUTES.items())
    navigation = ''.join(f'<a href="#{key}">{escape(heading)}</a>' for key, (heading, _) in zip(SECTIONS, sections))
    navigation += f'<a href="#sources">{copy["sources"]}</a>'
    parts = []
    for key, (heading, lines) in zip(SECTIONS, sections):
        parts.append(f'<section id="{key}"><h2>{escape(heading)}</h2>')
        for line in lines:
            if line.startswith('@table '):
                table = line.split()[1]
                refs = web_refs(historical_table_refs(table))
                if table == 'reform_comparison':
                    caption = escape(REFORM_COPY[lang]['title'])
                    parts.append(f'<h3 id="reform-comparison">{caption}{refs}</h3>'
                                 '<div class="reform-table" role="region" tabindex="0" aria-labelledby="reform-comparison">'
                                 f'{web_table(table, lang)}</div>')
                else:
                    caption = copy[table][0]
                    parts.append(f'<h3>{escape(caption)}{refs}</h3>{web_table(table, lang)}')
                if note := copy.get(f'{table}_note'):
                    parts.append(f'<p>{escape(note)}</p>')
            elif line.startswith('@figure '):
                figure = line.split()[1]
                if figure == 'reform-comparison':
                    caption, note, alt = COMPARISON_FIGURE[lang]
                    source = f'{base}assets/{lang}-{figure}.png'
                    refs = web_refs(historical_table_refs('reform_comparison'))
                    parts.append(
                        f'<figure id="reform-change-chart"><h3>{escape(caption)}</h3>'
                        f'<a href="{source}"><img width="1560" height="1200" src="{source}" '
                        f'alt="{escape(alt)}" loading="lazy"></a>'
                        f'<figcaption>{escape(note)}{refs}</figcaption>'
                        f'<p><a href="#reform-comparison">{escape(copy["data"])}</a></p></figure>'
                    )
                    continue
                if figure == 'overview':
                    caption, note, alt = overview_copy(lang)
                    parts.append(
                        f'<figure id="perceptions-and-bribery"><h3>{escape(caption)}</h3>'
                        f'<a href="{base}assets/{lang}-overview.png">'
                        f'<img width="1500" height="1590" src="{base}assets/{lang}-overview.png" '
                        f'alt="{escape(alt)}" loading="lazy"></a>'
                        f'<figcaption><p>{escape(note)}{web_refs(OVERVIEW_REFS)}</p>'
                        f'<p>{escape(copy["reform_note"])}{web_refs(REFORM_REFS)}</p></figcaption>'
                        f'<p><a href="{base}data/observations.csv" download>{copy["csv"]}</a></p></figure>'
                    )
                    continue
                caption, note, refs = copy['charts'][figure]
                parts.append(f'<figure><h3>{escape(caption)}</h3><img width="1440" height="605" '
                             f'src="{base}assets/{lang}-{figure}.png" alt="{escape(caption)}" loading="lazy">'
                             f'<figcaption>{escape(note)}{web_refs(refs)}</figcaption>'
                             f'<details><summary>{copy["data"]}</summary>{web_table(figure, lang)}</details></figure>')
            else:
                parts.append(f'<p>{web_body(line)}</p>')
        parts.append('</section>')
    references = ''.join(f'<li id="s-{key}"><a href="{escape(url)}">{escape(label)}</a></li>'
                         for key, (label, url) in SOURCES.items())
    html = f'''<!doctype html>
<html lang="{lang}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{escape(subtitle)}">
<meta name="author" content="{escape(AUTHOR)}">
<title>{escape(title)} | MoroccanCorruption</title>
<link rel="stylesheet" href="{base}style.css">
</head>
<body>
<header class="top"><div class="wrap"><a href="{base or './'}" class="brand"><bdi>MoroccanCorruption</bdi></a>
<nav class="languages" aria-label="{copy['contents']}">{language_links}</nav></div></header>
<div class="cover"><div class="wrap"><h1>{escape(title)}</h1>
<p class="byline"><bdi>{escape(AUTHOR)}</bdi></p><p>{escape(subtitle)}</p>
<div class="downloads"><a href="{base}assets/report-{lang}.pdf">{copy['pdf']}</a>
<a href="{base}assets/report-{lang}.docx" download>{copy['word']}</a>
<a href="{base}data/observations.csv" download>{copy['csv']}</a></div></div></div>
<main class="wrap report"><aside><nav aria-label="{copy['contents']}"><h2>{copy['contents']}</h2>{navigation}</nav></aside>
<article>{"".join(parts)}<section id="sources"><h2>{copy['sources']}</h2><ol class="sources">{references}</ol></section></article>
</main>
</body></html>
'''
    output = DOCS / route / 'index.html'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding='utf-8', newline='\n')


def element(tag, **attrs):
    node = OxmlElement('w:' + tag)
    for key, value in attrs.items():
        node.set(qn('w:' + key), str(value))
    return node


def hyperlink(parent, part, label, url):
    anchor = element('hyperlink')
    anchor.set(qn('r:id'), part.relate_to(url, RT.HYPERLINK, is_external=True))
    run = element('r')
    fmt = element('rPr')
    fmt.append(element('rStyle', val='Hyperlink'))
    run.append(fmt)
    text = element('t')
    text.text = label
    run.append(text)
    anchor.append(run)
    parent.append(anchor)


class Footnotes:
    def __init__(self, doc, rtl):
        self.rtl = rtl
        self.root = etree.Element(qn('w:footnotes'), nsmap={'w': nsmap['w'], 'r': nsmap['r']})
        for index, name in ((-1, 'separator'), (0, 'continuationSeparator')):
            note = element('footnote', type=name, id=index)
            paragraph = element('p')
            run = element('r')
            run.append(element(name))
            paragraph.append(run)
            note.append(paragraph)
            self.root.append(note)
        self.part = Part(PackURI('/word/footnotes.xml'),
                         'application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml',
                         b'', doc.part.package)
        doc.part.relate_to(self.part, RT.FOOTNOTES)

    def add(self, p, keys):
        if not keys:
            return
        index = len(self.root) - 1
        marker = p.add_run()
        marker.font.superscript = True
        marker._r.append(element('footnoteReference', id=index))
        note = element('footnote', id=index)
        paragraph = element('p')
        fmt = element('pPr')
        fmt.append(element('pStyle', val='FootnoteText'))
        if self.rtl:
            fmt.append(element('bidi'))
        paragraph.append(fmt)
        run = element('r')
        props = element('rPr')
        props.append(element('vertAlign', val='superscript'))
        run.append(props)
        run.append(element('footnoteRef'))
        paragraph.append(run)
        for i, key in enumerate(dict.fromkeys(keys)):
            run = element('r')
            text = element('t')
            text.set(qn('xml:space'), 'preserve')
            text.text = ' ' if i == 0 else '. '
            run.append(text)
            paragraph.append(run)
            hyperlink(paragraph, self.part, *SOURCES[key])
        note.append(paragraph)
        self.root.append(note)

    def finish(self):
        self.part._blob = etree.tostring(self.root, encoding='UTF-8', xml_declaration=True, standalone=True)


def word_table(doc, headers, rows, rtl, *, comparison=False):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Light Shading Accent 1'
    table.rows[0]._tr.get_or_add_trPr().append(element('tblHeader'))
    if rtl:
        table._tbl.tblPr.insert(0, element('bidiVisual'))
    for cell, header in zip(table.rows[0].cells, headers):
        cell.text = header
    for row in rows:
        for cell, value in zip(table.add_row().cells, row):
            text = str(value)
            if comparison and rtl:
                text = text.replace('\u2066', '\u200e').replace('\u2069', '\u200e')
            cell.text = text
    for row in table.rows:
        row._tr.get_or_add_trPr().append(element('cantSplit'))
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after = Pt(1)
                if comparison:
                    paragraph.paragraph_format.line_spacing = 1.05
                    if rtl:
                        paragraph._p.get_or_add_pPr().append(element('bidi'))
                    for run in paragraph.runs:
                        run.font.size = Pt(11)
                        run._element.get_or_add_rPr().append(element('szCs', val=22))


def write_word(lang, title, subtitle, sections):
    doc = Document()
    copy = COPY[lang]
    rtl = lang == 'ar'
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin = section.bottom_margin = Cm(2.15)
    section.left_margin = section.right_margin = Cm(2.25)
    doc.core_properties.title = title
    doc.core_properties.author = AUTHOR
    doc.core_properties.language = lang
    for name, size in [('Normal', 12), ('Title', 27), ('Subtitle', 14), ('Heading 1', 18),
                       ('Heading 2', 13), ('Caption', 10), ('Footnote Text', 9)]:
        if name not in doc.styles:
            doc.styles.add_style(name, 1)
        style = doc.styles[name]
        style.font.name, style.font.size = 'Times New Roman', Pt(size)
        style.font.color.rgb = RGBColor.from_string('153F38' if name.startswith('Heading') or name == 'Title' else '20292A')
        run_properties = style.element.get_or_add_rPr()
        fonts = run_properties.find(qn('w:rFonts'))
        for attribute in list(fonts.attrib):
            if 'theme' in attribute.lower():
                del fonts.attrib[attribute]
        fonts.set(qn('w:cs'), 'Times New Roman')
        run_properties.append(element('szCs', val=size * 2))
        fmt = style.paragraph_format
        fmt.space_before, fmt.space_after = Pt(8 if name.startswith('Heading') else 0), Pt(5)
        fmt.line_spacing = 1.12
        if rtl:
            style.element.get_or_add_pPr().append(element('bidi'))
    if 'Hyperlink' not in doc.styles:
        link_style = doc.styles.add_style('Hyperlink', 2)
        link_style.font.color.rgb = RGBColor.from_string('1B685C')
        link_style.font.underline = True
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer._p.append(element('fldSimple', instr='PAGE'))
    doc.add_paragraph(title, 'Title')
    byline = doc.add_paragraph()
    byline.paragraph_format.keep_with_next = True
    byline.add_run(AUTHOR).bold = True
    doc.add_paragraph(subtitle, 'Subtitle')
    doc.add_paragraph(copy['scope'])
    notes = Footnotes(doc, rtl)
    for heading, lines in sections:
        doc.add_heading(heading, 1)
        for line in lines:
            if line.startswith('@table '):
                table = line.split()[1]
                caption = REFORM_COPY[lang]['title'] if table == 'reform_comparison' else copy[table][0]
                heading = doc.add_heading(caption, 2)
                if table == 'reform_comparison':
                    heading.paragraph_format.page_break_before = True
                notes.add(heading, historical_table_refs(table))
                headers, rows = chart_rows(table, lang)
                word_table(doc, headers, rows, rtl, comparison=table == 'reform_comparison')
                if note := copy.get(f'{table}_note'):
                    doc.add_paragraph(note, 'Caption')
            elif line.startswith('@figure '):
                figure = line.split()[1]
                if figure == 'overview':
                    caption, note, alt = overview_copy(lang)
                    keys = OVERVIEW_REFS
                elif figure == 'reform-comparison':
                    caption, note, alt = COMPARISON_FIGURE[lang]
                    keys = historical_table_refs('reform_comparison')
                else:
                    caption, note, keys = copy['charts'][figure]
                    alt = caption
                p = doc.add_heading(caption, 2)
                p.paragraph_format.keep_with_next = True
                chart = doc.add_paragraph()
                chart.paragraph_format.keep_with_next = True
                chart.alignment = WD_ALIGN_PARAGRAPH.CENTER
                picture = chart.add_run().add_picture(str(ASSETS / f'{lang}-{figure}.png'), width=Cm(15.9))
                picture._inline.docPr.set('descr', alt)
                notes.add(doc.add_paragraph(note, 'Caption'), keys)
                if figure == 'overview':
                    notes.add(doc.add_paragraph(copy['reform_note']), REFORM_REFS)
            else:
                p = doc.add_paragraph()
                plain = SOURCE_RE.sub('', line)
                if rtl:
                    plain = plain.replace('\u2066', '\u200e').replace('\u2069', '\u200e')
                for index, piece in enumerate(plain.split('**')):
                    if piece:
                        p.add_run(piece).bold = index % 2 == 1
                notes.add(p, SOURCE_RE.findall(line))
    doc.add_heading(copy['annex'], 1)
    for figure, (caption, _, keys) in copy['charts'].items():
        heading = doc.add_heading(caption, 2)
        notes.add(heading, keys)
        headers, rows = chart_rows(figure, lang)
        if figure == 'cpi':
            rows = [tuple(first) + tuple(second) for first, second in zip(rows[:7], rows[7:])]
            headers = headers * 2
        word_table(doc, headers, rows, rtl)
    doc.add_heading(copy['sources'], 1).paragraph_format.page_break_before = True
    for label, url in SOURCES.values():
        p = doc.add_paragraph(style='Footnote Text')
        p.paragraph_format.space_after = Pt(2)
        hyperlink(p._p, doc.part, label, url)
    notes.finish()
    doc.save(ASSETS / f'report-{lang}.docx')


def write_data():
    with (DOCS / 'data/observations.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['indicator', 'observation_year', 'value', 'unit', 'denominator_or_meaning', 'comparability_note', 'source_url'])
        for year, score in DATA['cpi']:
            writer.writerow(['cpi', year, score, 'points out of 100', 'Perceived public-sector corruption',
                             'Comparable methodology from 2012', SOURCES['cpi' if year == 2025 else 'cpiarchive'][1]])
        for year, rate in DATA['firms']:
            writer.writerow(['firm_bribery_incidence', year, rate, 'percent', 'Covered establishments and transactions',
                             'Earlier benchmark; uncertain comparability' if year == 2007 else 'Survey benchmark; no interpolation', SOURCES['wbi'][1]])
        for service, rate, *_ in DATA['services']:
            writer.writerow([f'service_bribery_{service}', 2024, rate, 'percent', f'Respondents with relevant {service} contact',
                             'Different denominator for each service', SOURCES['afro'][1]])
        for key, year, value, unit, denominator, source in DATA['context']:
            writer.writerow([key, year, value, unit, denominator, 'Read within the source instrument', SOURCES[source][1]])
        for year, score, rank, total, count, spread, source in DATA['legacy_cpi']:
            writer.writerow(['legacy_cpi', year, score, 'points out of 10',
                             f'{count} constituent sources; rank {rank}/{total}; source standard deviation {spread}',
                             'Original release. Different source mix and country coverage. Break with 2012 methodology',
                             SOURCES[source][1]])
        for key, year, value, unit, denominator, note, source in DATA['early_context']:
            writer.writerow([key, year, value, unit, denominator, note, SOURCES[source][1] if source else ''])
        for year, score in DATA['period_cpi']:
            note = ('Original scale and method. Constituent sources can change between releases' if score is not None
                    else 'Morocco absent from the 2001 edition')
            writer.writerow(['legacy_cpi', year, score, 'points out of 10', 'Perceived public-sector corruption',
                             note, SOURCES['periodcpi' if score is not None else 'cpigap'][1]])
        for year, count, source in DATA['period_referrals']:
            note = ('Administrative output. Referral year, no inference about convictions or incidence' if source
                    else 'Count not verified in the annual report')
            writer.writerow(['court_criminal_referrals', year, count, 'cases',
                             'Cases sent to Minister of Justice by the prosecutor at the Court of Accounts',
                             note, SOURCES[source][1] if source else ''])
        for key, year, value, unit, denominator, note, source in DATA['period_context']:
            writer.writerow([key, year, value, unit, denominator, note, SOURCES[source][1] if source else ''])
        for period, count, scope, source in DATA['recent_referrals']:
            note = COPY['en']['recent_labels'][scope]
            writer.writerow(['court_criminal_referrals', period, count, 'cases',
                             'Cases referred by the prosecutor at the Court of Accounts',
                             note, SOURCES[source][1] if source else ''])
        for key, year, value, unit, denominator, note, source in DATA['recent_context']:
            writer.writerow([key, year, value, unit, denominator, note, SOURCES[source][1] if source else ''])


if __name__ == '__main__':
    write_data()
    for language in ROUTES:
        report = content(language)
        write_web(language, *report)
        write_word(language, *report)
