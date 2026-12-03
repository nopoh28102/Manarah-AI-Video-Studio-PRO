"""HyperFrames Deep Studio, Remotion Composition Browser & 17 Original Arabic/English Motion Templates."""
import copy
import html as html_mod
import json
import math
import os
import re
import shutil
import tempfile
import time
from pathlib import Path
from engine import ff, probe, duration, run, tool
from production import new_output, finalize, node_cli
from timeline_bridge import EXTENDED_PRESETS, _ass_color, _ass_ts

FORBIDDEN_SCENE_PATTERNS = [
    r'\brequire\s*\(',
    r'\bprocess\.',
    r'\bchild_process\b',
    r'\bipcRenderer\b',
    r'\bwindow\.studio\b',
    r'\bwindow\.top\b',
    r'\bwindow\.parent\b',
    r'\bdocument\.cookie\b',
    r'\bfetch\s*\(',
    r'\bXMLHttpRequest\b',
    r'\bWebSocket\b',
    r'file://',
    r'<script[^>]+src\s*=\s*["\']https?://',
]

MOTION_TEMPLATES = [
    {
        'id': 'educational-explainer',
        'category': 'Educational Explainers',
        'nameAr': 'شرح تعليمي منظم',
        'nameEn': 'Educational Explainer',
        'duration': 6.0,
        'rtl': True,
        'style': 'steps',
        'defaults': {
            'title': 'تطوّر اللغة لدى الأطفال',
            'subtitle': 'ثلاث مراحل أساسية للنمو اللغوي السليم',
            'items': ['التواصل البصري والإيماءات', 'الكلمات الأولى وتسمية الأشياء', 'بناء الجمل والحوار اليومي'],
            'badge': 'منارة للتعليم',
            'bgColor': '#0E1B2A',
            'primaryColor': '#2EC4B6',
            'accentColor': '#F4A261',
            'textColor': '#F4F7FB',
        },
    },
    {
        'id': 'speech-therapy-articulation',
        'category': 'Speech Therapy Animations',
        'nameAr': 'بطاقة تخاطب ونطق بالتشكيل',
        'nameEn': 'Speech Therapy Articulation',
        'duration': 6.0,
        'rtl': True,
        'style': 'phoneme',
        'defaults': {
            'title': 'تَدْرِيبُ حَرْفِ السِّينِ (س)',
            'subtitle': 'انْطِقْ بِبُطْءٍ مَعَ التَّشْكِيلِ وَالإِيقَاعِ',
            'items': ['سَـ — سَمَكَة', 'سُـ — سُلَحْفَاة', 'سِـ — سِتَارَة'],
            'badge': 'جلسة تخاطب',
            'bgColor': '#112233',
            'primaryColor': '#38BDF8',
            'accentColor': '#FBBF24',
            'textColor': '#FFFFFF',
        },
    },
    {
        'id': 'aba-visual-schedule',
        'category': 'ABA Educational Visuals',
        'nameAr': 'الجدول البصري ABA (أولاً / ثم)',
        'nameEn': 'ABA Visual Schedule (First / Then)',
        'duration': 5.5,
        'rtl': True,
        'style': 'aba',
        'defaults': {
            'title': 'الجدول البصري للجلسة',
            'subtitle': 'وضوح الخطوات يعزّز الاستقلالية والتعاون',
            'items': ['أولاً: مطابقة البطاقات (3 دقائق)', 'ثانياً: نطق الكلمة المستهدفة', 'المكافأة: وقت اللعب المفضّل'],
            'badge': 'تحليل السلوك ABA',
            'bgColor': '#0F2421',
            'primaryColor': '#34D399',
            'accentColor': '#F59E0B',
            'textColor': '#ECFDF5',
        },
    },
    {
        'id': 'scientific-diagram',
        'category': 'Scientific Animations',
        'nameAr': 'رسم علمي ومفاهيمي',
        'nameEn': 'Scientific Concept Diagram',
        'duration': 6.0,
        'rtl': True,
        'style': 'diagram',
        'defaults': {
            'title': 'المعالجة السمعية واللغوية في الدماغ',
            'subtitle': 'مسار استقبال الصوت وفهم المعنى وإنتاج الكلام',
            'items': ['الاستقبال السمعي', 'التحليل الدلالي', 'التخطيط الحركي للنطق'],
            'badge': 'شرح علمي',
            'bgColor': '#0B132B',
            'primaryColor': '#60A5FA',
            'accentColor': '#A78BFA',
            'textColor': '#F1F5F9',
        },
    },
    {
        'id': 'medical-clinical',
        'category': 'Medical Animations',
        'nameAr': 'إرشاد طبي وإكلينيكي',
        'nameEn': 'Medical & Clinical Visual',
        'duration': 6.0,
        'rtl': True,
        'style': 'clinical',
        'defaults': {
            'title': 'مؤشرات التدخل المبكر',
            'subtitle': 'التقييم المتخصص يمنح الطفل أفضل فرص النمو',
            'items': ['التواصل البصري المشترك', 'الاستجابة للاسم والأصوات', 'التقليد والتفاعل الاجتماعي'],
            'badge': 'دليل إكلينيكي',
            'bgColor': '#0D1F2D',
            'primaryColor': '#2DD4BF',
            'accentColor': '#38BDF8',
            'textColor': '#F8FAFC',
        },
    },
    {
        'id': 'animated-statistics',
        'category': 'Animated Statistics',
        'nameAr': 'إحصائيات وأعمدة بيانات متحركة',
        'nameEn': 'Animated Bar Statistics',
        'duration': 6.0,
        'rtl': True,
        'style': 'stats',
        'defaults': {
            'title': 'تقدم مهارات التواصل بعد 12 أسبوعاً',
            'subtitle': 'بيانات توضيحية قابلة للتعديل حسب تقريرك',
            'items': ['الفهم اللغوي: 85%', 'المفردات التعبيرية: 72%', 'التفاعل الاجتماعي: 91%'],
            'badge': 'إحصائيات',
            'bgColor': '#101827',
            'primaryColor': '#10B981',
            'accentColor': '#F59E0B',
            'textColor': '#F9FAFB',
        },
    },
    {
        'id': 'infographic-steps',
        'category': 'Infographics',
        'nameAr': 'إنفوجرافيك خطوات العمل',
        'nameEn': 'Step-by-Step Infographic',
        'duration': 6.0,
        'rtl': True,
        'style': 'steps',
        'defaults': {
            'title': 'خطة الجلسة المنزلية اليومية',
            'subtitle': '15 دقيقة يومياً تصنع فرقاً حقيقياً',
            'items': ['اختيار بيئة هادئة بلا مشتتات', 'استخدام جمل قصيرة وواضحة', 'تعزيز كل محاولة إيجابية فوراً'],
            'badge': 'إنفوجرافيك',
            'bgColor': '#171C2E',
            'primaryColor': '#818CF8',
            'accentColor': '#34D399',
            'textColor': '#F8FAFC',
        },
    },
    {
        'id': 'product-commercial',
        'category': 'Product Commercials',
        'nameAr': 'إعلان منتج احترافي',
        'nameEn': 'Product Commercial Showcase',
        'duration': 5.0,
        'rtl': True,
        'style': 'commercial',
        'defaults': {
            'title': 'منصة منارة التعليمية المتكاملة',
            'subtitle': 'أدوات متخصصة للأخصائيين والأهالي في مكان واحد',
            'items': ['خطط فردية ذكية', 'مكتبة تدريبات مرئية', 'تقارير تقدم فورية'],
            'badge': 'عرض خاص',
            'bgColor': '#1A1423',
            'primaryColor': '#F43F5E',
            'accentColor': '#FBBF24',
            'textColor': '#FFFFFF',
        },
    },
    {
        'id': 'social-media-ad',
        'category': 'Social Media Ads',
        'nameAr': 'إعلان سريع لمنصات التواصل',
        'nameEn': 'Social Media Ad Punch',
        'duration': 4.5,
        'rtl': True,
        'style': 'kinetic',
        'defaults': {
            'title': 'هل لاحظت تأخر الكلام؟',
            'subtitle': 'ابدأ التقييم المبكر اليوم بخطوات بسيطة',
            'items': ['تقييم واضح', 'خطة عملية', 'متابعة مستمرة'],
            'badge': 'شاهد الآن',
            'bgColor': '#121826',
            'primaryColor': '#06B6D4',
            'accentColor': '#F97316',
            'textColor': '#FFFFFF',
        },
    },
    {
        'id': 'logo-reveal',
        'category': 'Logo Reveals',
        'nameAr': 'كشف شعار هندسي متحرك',
        'nameEn': 'Geometric Logo Reveal',
        'duration': 4.0,
        'rtl': True,
        'style': 'logo',
        'defaults': {
            'title': 'منارة',
            'subtitle': 'MANARAH AI STUDIO',
            'items': ['نُضيء طريق التعلّم والتواصل'],
            'badge': 'M',
            'bgColor': '#09111A',
            'primaryColor': '#2EC4B6',
            'accentColor': '#D9A066',
            'textColor': '#FFFFFF',
        },
    },
    {
        'id': 'intro-opener',
        'category': 'Intros & Outros',
        'nameAr': 'مقدمة حلقة / درس',
        'nameEn': 'Episode Intro Opener',
        'duration': 4.5,
        'rtl': True,
        'style': 'opener',
        'defaults': {
            'title': 'سلسلة مهارات النطق والتواصل',
            'subtitle': 'الحلقة الأولى — بناء الانتباه المشترك',
            'items': ['إعداد وتقديم: فريق منارة'],
            'badge': 'مقدمة',
            'bgColor': '#0F172A',
            'primaryColor': '#38BDF8',
            'accentColor': '#F4A261',
            'textColor': '#F8FAFC',
        },
    },
    {
        'id': 'outro-cta',
        'category': 'Intros & Outros',
        'nameAr': 'خاتمة ودعوة للمتابعة',
        'nameEn': 'Outro & Call To Action',
        'duration': 4.5,
        'rtl': True,
        'style': 'opener',
        'defaults': {
            'title': 'شكراً لمتابعتكم',
            'subtitle': 'اشترك في القناة وشارك الفيديو مع من يحتاجه',
            'items': ['منصة منارة | أدلة مجانية للأهالي والأخصائيين'],
            'badge': 'تابعنا',
            'bgColor': '#0B1722',
            'primaryColor': '#2EC4B6',
            'accentColor': '#FBBF24',
            'textColor': '#FFFFFF',
        },
    },
    {
        'id': 'animated-title',
        'category': 'Animated Titles',
        'nameAr': 'عنوان فصل سينمائي',
        'nameEn': 'Cinematic Chapter Title',
        'duration': 4.0,
        'rtl': True,
        'style': 'title',
        'defaults': {
            'title': 'الفصل الثاني: التواصل الوظيفي',
            'subtitle': 'تطبيقات عملية داخل البيت والمدرسة',
            'items': [],
            'badge': '02',
            'bgColor': '#111622',
            'primaryColor': '#D9A066',
            'accentColor': '#45C9BB',
            'textColor': '#F8FAFC',
        },
    },
    {
        'id': 'lower-third',
        'category': 'Lower Thirds',
        'nameAr': 'شريط تعريفي للمتحدث',
        'nameEn': 'Broadcast Lower Third',
        'duration': 5.0,
        'rtl': True,
        'style': 'lower_third',
        'defaults': {
            'title': 'أ. سارة المنصور',
            'subtitle': 'أخصائية التخاطب وتعديل السلوك — منصة منارة',
            'items': [],
            'badge': 'أخصائي معتمد',
            'bgColor': '#0D131F',
            'primaryColor': '#2EC4B6',
            'accentColor': '#F4A261',
            'textColor': '#FFFFFF',
        },
    },
    {
        'id': 'kinetic-typography',
        'category': 'Kinetic Typography',
        'nameAr': 'تايبوجرافي حركي متتابع',
        'nameEn': 'Kinetic Typography Sequence',
        'duration': 5.0,
        'rtl': True,
        'style': 'kinetic',
        'defaults': {
            'title': 'كل طفل يستحق أن يُسمَع صوته',
            'subtitle': 'التواصل رحلة نخطوها معاً بثقة وهدوء',
            'items': ['اصبر', 'استمع', 'شجّع'],
            'badge': 'رسالة منارة',
            'bgColor': '#0C121D',
            'primaryColor': '#F59E0B',
            'accentColor': '#2EC4B6',
            'textColor': '#FFFFFF',
        },
    },
    {
        'id': 'animated-background',
        'category': 'Animated Backgrounds',
        'nameAr': 'خلفية هندسية متحركة',
        'nameEn': 'Animated Geometric Background',
        'duration': 6.0,
        'rtl': True,
        'style': 'background',
        'defaults': {
            'title': '',
            'subtitle': '',
            'items': [],
            'badge': '',
            'bgColor': '#0D1B2A',
            'primaryColor': '#1B4965',
            'accentColor': '#2EC4B6',
            'textColor': '#FFFFFF',
        },
    },
    {
        'id': 'character-explainer',
        'category': 'Character-based Explainers',
        'nameAr': 'مشهد شرح مع فقاعة شخصية',
        'nameEn': 'Character Explainer Dialogue',
        'duration': 6.0,
        'rtl': True,
        'style': 'character',
        'defaults': {
            'title': 'مرحباً يا أصدقاء! أنا نور من منارة',
            'subtitle': 'اليوم سنتعلم معاً كيف نطلب ما نريد بكلمة واضحة',
            'items': ['انظر إلى الشخص', 'قل الكلمة بهدوء', 'ابتسم وانتظر الإجابة'],
            'badge': 'شخصية نور',
            'bgColor': '#122031',
            'primaryColor': '#38BDF8',
            'accentColor': '#FB923C',
            'textColor': '#FFFFFF',
        },
    },
]

TEMPLATE_MAP = {t['id']: t for t in MOTION_TEMPLATES}


def list_templates():
    return copy.deepcopy(MOTION_TEMPLATES)


def sanitize_scene_security(html_code, css_code='', js_code=''):
    """Ensure AI-generated or user-edited HyperFrames code cannot escape sandbox."""
    combined = f'{html_code}\n{css_code}\n{js_code}'
    for pattern in FORBIDDEN_SCENE_PATTERNS:
        if re.search(pattern, combined, re.IGNORECASE):
            raise ValueError(f'Blocked unsafe pattern in motion scene: {pattern}')
    if len(combined) > 300_000:
        raise ValueError('Motion scene code exceeds 300 KB safety limit')
    return True


def _clean_hex(color, fallback='#112233'):
    raw = str(color or '').strip().lstrip('#')
    if re.fullmatch(r'[0-9A-Fa-f]{6}', raw):
        return '#' + raw.upper()
    return fallback


def build_hyperframes_html(template_id, props, width=1920, height=1080, dur=6.0):
    """Build a self-contained, sandbox-safe HyperFrames HTML/CSS/JS composition with live seek hook."""
    tpl = TEMPLATE_MAP.get(template_id, MOTION_TEMPLATES[0])
    merged = {**tpl['defaults'], **(props or {})}
    rtl = bool(merged.get('rtl', tpl.get('rtl', True)))
    title = html_mod.escape(str(merged.get('title', '')))
    subtitle = html_mod.escape(str(merged.get('subtitle', '')))
    badge = html_mod.escape(str(merged.get('badge', '')))
    items = [html_mod.escape(str(x)) for x in (merged.get('items') or [])[:5]]
    bg = _clean_hex(merged.get('bgColor'), '#0E1B2A')
    primary = _clean_hex(merged.get('primaryColor'), '#2EC4B6')
    accent = _clean_hex(merged.get('accentColor'), '#F4A261')
    fg = _clean_hex(merged.get('textColor'), '#F4F7FB')
    style_kind = tpl.get('style', 'steps')
    direction = 'rtl' if rtl else 'ltr'

    # Extract percentages for stats template
    items_html = []
    for i, item in enumerate(items):
        m = re.search(r'(\d{1,3})\s*%', item)
        pct = min(100, max(10, int(m.group(1)))) if m else (70 + i * 10)
        bar = f'<div class="bar-track"><div class="bar-fill" style="--pct:{pct}%"></div></div>' if style_kind == 'stats' else ''
        items_html.append(
            f'<div class="card" data-start="{0.6 + i * 0.45:.2f}" data-duration="{max(1.0, dur - 0.6 - i * 0.45):.2f}">'
            f'<span class="idx">{i+1}</span><div class="card-body"><div class="card-text">{item}</div>{bar}</div></div>'
        )
    cards_markup = '\n      '.join(items_html)
    badge_markup = f'<div class="badge" data-start="0.1" data-duration="{dur:.2f}">{badge}</div>' if badge else ''

    css = f"""
:root {{
  --bg: {bg}; --primary: {primary}; --accent: {accent}; --fg: {fg};
  --t: 0; --dur: {dur:.2f};
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: 100%; height: 100%; overflow: hidden;
  background: radial-gradient(circle at 18% 20%, color-mix(in srgb, var(--primary) 26%, var(--bg)), var(--bg) 68%);
  color: var(--fg);
  font-family: "Segoe UI", "Cairo", "Tajawal", Tahoma, Arial, sans-serif;
  direction: {direction};
}}
.stage {{
  position: relative; width: 100%; height: 100%;
  display: flex; flex-direction: column; justify-content: center;
  padding: 7% 8%; gap: 22px;
}}
.orb {{
  position: absolute; border-radius: 50%; filter: blur(48px); opacity: 0.35; pointer-events: none;
}}
.orb.a {{ width: 38vw; height: 38vw; background: var(--primary); top: -10%; inset-inline-end: -8%; }}
.orb.b {{ width: 28vw; height: 28vw; background: var(--accent); bottom: -12%; inset-inline-start: -6%; }}
.accent-line {{
  width: 120px; height: 6px; border-radius: 99px;
  background: linear-gradient(90deg, var(--primary), var(--accent));
}}
.badge {{
  display: inline-flex; align-self: flex-start; padding: 8px 18px; border-radius: 999px;
  background: color-mix(in srgb, var(--primary) 22%, transparent);
  border: 1px solid color-mix(in srgb, var(--primary) 65%, transparent);
  color: var(--primary); font-weight: 700; font-size: clamp(12px, 1.5vw, 22px);
}}
h1 {{
  font-size: clamp(24px, 4.4vw, 68px); font-weight: 800; line-height: 1.25;
  text-shadow: 0 8px 28px rgba(0,0,0,0.35);
}}
.sub {{
  font-size: clamp(14px, 2.1vw, 32px); opacity: 0.86; max-width: 82%; line-height: 1.5;
}}
.cards {{
  display: grid; gap: 14px; margin-top: 10px;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
}}
.card {{
  display: flex; align-items: center; gap: 14px; padding: 16px 20px; border-radius: 16px;
  background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14);
  backdrop-filter: blur(8px); transition: transform 0.25s ease, opacity 0.25s ease;
}}
.idx {{
  width: 38px; height: 38px; border-radius: 10px; flex-shrink: 0;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  color: #09111a; font-weight: 900; display: grid; place-items: center; font-size: 18px;
}}
.card-body {{ flex: 1; display: flex; flex-direction: column; gap: 8px; }}
.card-text {{ font-size: clamp(13px, 1.7vw, 24px); font-weight: 600; }}
.bar-track {{ width: 100%; height: 10px; background: rgba(255,255,255,0.12); border-radius: 99px; overflow: hidden; }}
.bar-fill {{ width: var(--pct, 75%); height: 100%; background: linear-gradient(90deg, var(--primary), var(--accent)); border-radius: 99px; }}
.stage.lower_third {{ justify-content: flex-end; padding-bottom: 6%; }}
.stage.lower_third .lt-box {{
  background: rgba(12,18,29,0.88); border-inline-start: 6px solid var(--primary);
  padding: 20px 28px; border-radius: 12px; max-width: 68%;
}}
"""

    js = """
(function(){
  function clamp(v, lo, hi){ return Math.max(lo, Math.min(hi, v)); }
  function easeOut(x){ return 1 - Math.pow(1 - clamp(x, 0, 1), 3); }
  function applyTime(t){
    document.documentElement.style.setProperty('--t', String(t));
    var nodes = document.querySelectorAll('[data-start]');
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];
      var s = parseFloat(el.getAttribute('data-start') || '0');
      var p = easeOut((t - s) / 0.55);
      el.style.opacity = String(p);
      el.style.transform = 'translateY(' + ((1 - p) * 24).toFixed(1) + 'px)';
    }
    var orbs = document.querySelectorAll('.orb');
    for (var j = 0; j < orbs.length; j++) {
      var shift = Math.sin(t * 1.4 + j * 1.8) * 18;
      orbs[j].style.transform = 'translate(' + shift.toFixed(1) + 'px,' + (-shift * 0.6).toFixed(1) + 'px)';
    }
  }
  window.__MANARAH_SEEK__ = applyTime;
  var start = performance.now();
  var dur = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--dur')) || 6;
  function loop(now){
    if (!window.__MANARAH_PAUSED__) {
      var t = ((now - start) / 1000) % dur;
      applyTime(t);
    }
    requestAnimationFrame(loop);
  }
  applyTime(0.9);
  requestAnimationFrame(loop);
})();
"""

    if style_kind == 'lower_third':
        inner = f'<div class="lt-box" data-start="0.15" data-duration="{dur:.2f}">{badge_markup}<h1>{title}</h1><p class="sub">{subtitle}</p></div>'
    else:
        inner = (
            f'{badge_markup}'
            f'<div class="accent-line" data-start="0.18" data-duration="{dur:.2f}"></div>'
            f'<h1 data-start="0.22" data-duration="{dur:.2f}">{title}</h1>'
            f'<p class="sub" data-start="0.38" data-duration="{dur:.2f}">{subtitle}</p>'
            f'<div class="cards">{cards_markup}</div>'
        )

    doc = f"""<!doctype html>
<html lang="{'ar' if rtl else 'en'}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width={width},height={height},initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' ws: wss:;">
<title>{title or 'Manarah Motion'}</title>
<style>{css}</style>
</head>
<body>
  <div id="root" data-composition-id="{html_mod.escape(template_id)}" data-start="0" data-width="{width}" data-height="{height}" data-fps="30" data-duration="{dur:.2f}" style="position:relative;width:100%;height:100%;overflow:hidden;">
    <div class="orb a"></div>
    <div class="orb b"></div>
    <main class="stage {html_mod.escape(style_kind)}" data-start="0" data-duration="{dur:.2f}">
      {inner}
    </main>
  </div>
<script>{js}</script>
</body>
</html>"""
    return doc, css, js


def motion_workspace_root():
    base = Path(os.environ.get('MANARAH_DB', str(Path.home() / '.manarah-projects.sqlite'))).parent
    root = base / 'motion-projects'
    root.mkdir(parents=True, exist_ok=True)
    return root


def hyperframes_create_project(name, template_id='educational-explainer', props=None, duration_sec=None, preset='landscape', workspace=None):
    """Create a managed, editable, versioned HyperFrames motion project inside Manarah."""
    safe_name = re.sub(r'[^A-Za-z0-9_\-\u0600-\u06FF ]+', '', str(name or 'motion-scene')).strip()[:60] or 'motion-scene'
    slug = re.sub(r'\s+', '-', safe_name) + '-' + str(int(time.time()))[-6:]
    tpl = TEMPLATE_MAP.get(template_id, MOTION_TEMPLATES[0])
    dur = max(2.0, min(60.0, float(duration_sec if duration_sec is not None else tpl['duration'])))
    w, h = EXTENDED_PRESETS.get(preset, (1920, 1080))
    merged = {**tpl['defaults'], **(props or {}), 'rtl': tpl.get('rtl', True)}
    html_doc, css, js = build_hyperframes_html(tpl['id'], merged, w, h, dur)
    sanitize_scene_security(html_doc)

    root = Path(workspace).resolve() if workspace else motion_workspace_root()
    folder = root / slug
    folder.mkdir(parents=True, exist_ok=True)
    (folder / '.versions').mkdir(exist_ok=True)

    meta = {
        'engine': 'hyperframes',
        'schemaVersion': 1,
        'name': safe_name,
        'templateId': tpl['id'],
        'category': tpl['category'],
        'preset': preset,
        'width': w,
        'height': h,
        'fps': 30,
        'duration': dur,
        'props': merged,
        'version': 1,
        'updatedAt': time.time(),
    }
    (folder / 'index.html').write_text(html_doc, encoding='utf-8')
    (folder / 'scene.css').write_text(css, encoding='utf-8')
    (folder / 'scene.js').write_text(js, encoding='utf-8')
    (folder / 'manarah-scene.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    (folder / '.versions' / 'v1.json').write_text(json.dumps({'meta': meta, 'html': html_doc}, ensure_ascii=False), encoding='utf-8')
    return {'folder': str(folder), 'meta': meta, 'html': html_doc}


def hyperframes_list_projects(workspace=None):
    root = Path(workspace).resolve() if workspace else motion_workspace_root()
    if not root.is_dir():
        return []
    rows = []
    for d in sorted(root.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        mf = d / 'manarah-scene.json'
        if d.is_dir() and mf.is_file():
            try:
                meta = json.loads(mf.read_text(encoding='utf-8'))
                rows.append({'folder': str(d), **meta})
            except Exception:
                continue
    return rows[:100]


def hyperframes_load_project(folder):
    root = Path(folder).resolve(strict=True)
    mf = root / 'manarah-scene.json'
    hf = root / 'index.html'
    if not mf.is_file() or not hf.is_file():
        raise ValueError('Not a valid Manarah HyperFrames project')
    meta = json.loads(mf.read_text(encoding='utf-8'))
    html_doc = hf.read_text(encoding='utf-8')
    sanitize_scene_security(html_doc)
    return {'folder': str(root), 'meta': meta, 'html': html_doc}


def hyperframes_update_project(folder, props=None, html_override=None, duration_sec=None, preset=None):
    """Update properties or HTML of a HyperFrames project with automatic version history."""
    root = Path(folder).resolve(strict=True)
    loaded = hyperframes_load_project(root)
    meta = loaded['meta']
    if preset and preset in EXTENDED_PRESETS:
        meta['preset'] = preset
        meta['width'], meta['height'] = EXTENDED_PRESETS[preset]
    if duration_sec is not None:
        meta['duration'] = max(2.0, min(60.0, float(duration_sec)))
    if isinstance(props, dict):
        meta['props'] = {**meta.get('props', {}), **props}
    if html_override is not None:
        sanitize_scene_security(html_override)
        html_doc = html_override
    else:
        html_doc, css, js = build_hyperframes_html(meta.get('templateId', 'educational-explainer'), meta['props'], meta['width'], meta['height'], meta['duration'])
        (root / 'scene.css').write_text(css, encoding='utf-8')
        (root / 'scene.js').write_text(js, encoding='utf-8')
    meta['version'] = int(meta.get('version', 1)) + 1
    meta['updatedAt'] = time.time()
    (root / 'index.html').write_text(html_doc, encoding='utf-8')
    (root / 'manarah-scene.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    vdir = root / '.versions'
    vdir.mkdir(exist_ok=True)
    (vdir / f"v{meta['version']}.json").write_text(json.dumps({'meta': meta, 'html': html_doc}, ensure_ascii=False), encoding='utf-8')
    return {'folder': str(root), 'meta': meta, 'html': html_doc}


def _render_template_ffmpeg(template_id, props, output, preset='landscape', duration_sec=6.0, progress=lambda s: None):
    """High-craft deterministic multi-layer FFmpeg motion graphics renderer (Arabic RTL + graphics)."""
    tpl = TEMPLATE_MAP.get(template_id, MOTION_TEMPLATES[0])
    merged = {**tpl['defaults'], **(props or {})}
    if preset not in EXTENDED_PRESETS:
        raise ValueError('Invalid preset')
    w, h = EXTENDED_PRESETS[preset]
    dur = max(2.0, min(60.0, float(duration_sec)))
    out = new_output(output)
    bg_hex = _clean_hex(merged.get('bgColor'), '#0E1B2A').lstrip('#')
    prim_hex = _clean_hex(merged.get('primaryColor'), '#2EC4B6').lstrip('#')
    acc_hex = _clean_hex(merged.get('accentColor'), '#F4A261').lstrip('#')
    fg_hex = _clean_hex(merged.get('textColor'), '#F4F7FB')

    title = str(merged.get('title', '')).replace('\\', '／').replace('{', '(').replace('}', ')').replace('\n', ' ').strip()[:140]
    subtitle = str(merged.get('subtitle', '')).replace('\\', '／').replace('{', '(').replace('}', ')').replace('\n', ' ').strip()[:200]
    badge = str(merged.get('badge', '')).replace('\\', '／').replace('{', '(').replace('}', ')').strip()[:60]
    items = [str(x).replace('\\', '／').replace('{', '(').replace('}', ')').strip()[:100] for x in (merged.get('items') or [])[:5] if str(x).strip()]
    style_kind = tpl.get('style', 'steps')

    sz_title = max(24, min(w, h) // 13)
    sz_sub = max(16, min(w, h) // 24)
    sz_item = max(16, min(w, h) // 26)
    sz_badge = max(13, min(w, h) // 32)
    c_fg = _ass_color(fg_hex, 0)
    c_prim = _ass_color('#' + prim_hex, 0)
    c_acc = _ass_color('#' + acc_hex, 0)
    c_shadow = _ass_color('#080C12', 110)

    ass_lines = [
        '[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {w}', f'PlayResY: {h}', 'WrapStyle: 0',
        '[V4+ Styles]',
        'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
        f'Style: Badge,Segoe UI,{sz_badge},{c_prim},{c_prim},{c_shadow},{c_shadow},-1,0,0,0,100,100,0,0,1,1,1,5,40,40,20,1',
        f'Style: Title,Segoe UI,{sz_title},{c_fg},{c_fg},{c_shadow},{c_shadow},-1,0,0,0,100,100,0,0,1,2,2,5,60,60,20,1',
        f'Style: Sub,Segoe UI,{sz_sub},{c_acc},{c_acc},{c_shadow},{c_shadow},0,0,0,0,100,100,0,0,1,1,1,5,60,60,20,1',
        f'Style: Item,Segoe UI,{sz_item},{c_fg},{c_fg},{c_shadow},{c_shadow},-1,0,0,0,100,100,0,0,1,1,1,5,80,80,20,1',
        '[Events]',
        'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
    ]

    cx = w // 2
    if style_kind == 'lower_third':
        ty = int(h * 0.78)
        sy = int(h * 0.87)
        if badge:
            ass_lines.append(f'Dialogue: 2,{_ass_ts(0.1)},{_ass_ts(dur)},Badge,,0,0,0,,{{\\pos({cx},{int(h*0.70)})\\fad(250,250)}}{badge}')
        if title:
            ass_lines.append(f'Dialogue: 2,{_ass_ts(0.15)},{_ass_ts(dur)},Title,,0,0,0,,{{\\move({cx+40},{ty},{cx},{ty},0,420)\\fad(280,300)}}{title}')
        if subtitle:
            ass_lines.append(f'Dialogue: 2,{_ass_ts(0.3)},{_ass_ts(dur)},Sub,,0,0,0,,{{\\move({cx+40},{sy},{cx},{sy},0,420)\\fad(280,300)}}{subtitle}')
    else:
        if badge:
            ass_lines.append(f'Dialogue: 2,{_ass_ts(0.1)},{_ass_ts(dur)},Badge,,0,0,0,,{{\\pos({cx},{int(h*0.14)})\\fad(260,300)}}{badge}')
        if title:
            ty = int(h * (0.28 if items else 0.44))
            ass_lines.append(f'Dialogue: 2,{_ass_ts(0.18)},{_ass_ts(dur)},Title,,0,0,0,,{{\\move({cx},{ty+int(h*0.04)},{cx},{ty},0,520)\\fad(320,350)}}{title}')
        if subtitle:
            sy = int(h * (0.40 if items else 0.58))
            ass_lines.append(f'Dialogue: 2,{_ass_ts(0.35)},{_ass_ts(dur)},Sub,,0,0,0,,{{\\move({cx},{sy+int(h*0.03)},{cx},{sy},0,500)\\fad(300,350)}}{subtitle}')
        for idx, item in enumerate(items):
            st = min(dur - 0.6, 0.7 + idx * 0.48)
            iy = int(h * (0.55 + idx * (0.34 / max(1, len(items)))))
            ass_lines.append(f'Dialogue: 2,{_ass_ts(st)},{_ass_ts(dur)},Item,,0,0,0,,{{\\move({cx},{iy+28},{cx},{iy},0,420)\\fad(260,300)}}{idx+1}.  {item}')

    # Animated geometric visual layers (cards, animated accent bar, animated stats bars, subtle motion)
    vf_parts = [
        f"drawbox=x={int(w*0.06)}:y={int(h*0.08)}:w={int(w*0.88)}:h={int(h*0.84)}:color=0x{prim_hex}@0.25:t=2",
    ]
    if style_kind == 'lower_third':
        vf_parts.append(f"drawbox=x={int(w*0.08)}:y={int(h*0.66)}:w={int(w*0.84)}:h={int(h*0.26)}:color=0x0A101B@0.85:t=fill")
        vf_parts.append(f"drawbox=x={int(w*0.08)}:y={int(h*0.66)}:w={max(6, w//120)}:h={int(h*0.26)}:color=0x{prim_hex}@0.95:t=fill")
    else:
        # Animated top accent ribbon + decorative side accents
        bar_y = int(h * (0.47 if items else 0.66))
        vf_parts.append(f"drawbox=x={int(w*0.32)}:y={bar_y}:w={int(w*0.36)}:h={max(4, h//130)}:color=0x{acc_hex}@0.92:t=fill")
        if style_kind == 'stats' and items:
            for idx, item in enumerate(items):
                m = re.search(r'(\d{1,3})\s*%', item)
                pct = min(100, max(12, int(m.group(1)))) if m else (65 + idx * 10)
                iy = int(h * (0.55 + idx * (0.34 / max(1, len(items))))) + int(h * 0.03)
                bw = int(w * 0.56 * (pct / 100.0))
                vf_parts.append(f"drawbox=x={int(w*0.22)}:y={iy}:w={int(w*0.56)}:h={max(6,h//75)}:color=0xFFFFFF@0.12:t=fill")
                vf_parts.append(f"drawbox=x={int(w*0.22)}:y={iy}:w={bw}:h={max(6,h//75)}:color=0x{prim_hex}@0.88:t=fill")
        elif items:
            for idx in range(len(items)):
                iy = int(h * (0.55 + idx * (0.34 / max(1, len(items))))) - int(h * 0.042)
                vf_parts.append(f"drawbox=x={int(w*0.14)}:y={iy}:w={int(w*0.72)}:h={int(h*0.082)}:color=0xFFFFFF@0.06:t=fill")
                vf_parts.append(f"drawbox=x={int(w*0.855)}:y={iy}:w={max(5,w//180)}:h={int(h*0.082)}:color=0x{prim_hex}@0.9:t=fill")

    vf_parts.append('ass=scene.ass')
    vf_parts.append(f'fade=t=in:st=0:d=0.35,fade=t=out:st={max(0.1, dur-0.4):.3f}:d=0.4')

    with tempfile.TemporaryDirectory(prefix='hf-render-', dir=out.parent) as tmp:
        p = Path(tmp)
        (p / 'scene.ass').write_text('\n'.join(ass_lines) + '\n', encoding='utf-8')
        temp_mp4 = p / 'motion.mp4'
        progress(f'Rendering motion template: {tpl["nameEn"]} ({w}x{h})')
        ff([
            '-f', 'lavfi', '-i', f'color=c=0x{bg_hex}:s={w}x{h}:r=30:d={dur:.3f}',
            '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
            '-t', f'{dur:.3f}',
            '-vf', ','.join(vf_parts),
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-ar', '48000', '-ac', '2', '-movflags', '+faststart',
            str(temp_mp4),
        ], p)
        return finalize(temp_mp4, out)


def hyperframes_render_project(folder, output, progress=lambda s: None):
    """Render a HyperFrames project using HyperFrames CLI when installed, or built-in deterministic motion engine."""
    loaded = hyperframes_load_project(folder)
    meta = loaded['meta']
    out = new_output(output)
    used_engine = 'manarah-deterministic-motion'
    try:
        hf_cli = tool('hyperframes')
    except Exception:
        hf_cli = None
    if hf_cli and os.environ.get('MANARAH_MOTION_RENDERER', 'auto') != 'ffmpeg':
        try:
            progress('HyperFrames CLI detected; attempting native HyperFrames render')
            with tempfile.TemporaryDirectory(dir=out.parent, prefix='hf-cli-', ignore_cleanup_errors=True) as d:
                tmp = Path(d) / 'render.mp4'
                run([hf_cli, 'render', str(Path(folder)), '--output', str(tmp), '--low-memory-mode'], cwd=out.parent, timeout=1800)
                if tmp.is_file() and tmp.stat().st_size > 0:
                    res = finalize(tmp, out)
                    used_engine = 'hyperframes-cli'
                    return {
                        **res,
                        'renderer': used_engine,
                        'engineMetadata': {
                            'engine': 'hyperframes',
                            'projectPath': str(Path(folder).resolve()),
                            'templateId': meta.get('templateId'),
                            'version': meta.get('version', 1),
                            'editableProps': meta.get('props', {}),
                        },
                    }
        except Exception as e:
            progress(f'HyperFrames CLI render fallback ({str(e)[:120]}); using Manarah local renderer')

    # Render via Manarah's built-in deterministic motion compositor (always produces real verified MP4)
    res = _render_template_ffmpeg(
        meta.get('templateId', 'educational-explainer'),
        meta.get('props', {}),
        out,
        preset=meta.get('preset', 'landscape'),
        duration_sec=meta.get('duration', 6.0),
        progress=progress,
    )
    return {
        **res,
        'renderer': used_engine,
        'engineMetadata': {
            'engine': 'hyperframes',
            'projectPath': str(Path(folder).resolve()),
            'templateId': meta.get('templateId'),
            'version': meta.get('version', 1),
            'editableProps': meta.get('props', {}),
        },
    }


def hyperframes_ai_generate(brief, provider='codex', model='', preset='landscape', duration_sec=6.0, workspace=None, ask=None):
    """Use connected Codex/Claude/Antigravity to generate a structured HyperFrames motion scene project."""
    if not 1 <= len(str(brief or '').strip()) <= 4000:
        raise ValueError('Enter a motion graphics brief (1–4000 characters)')
    if ask is None:
        from ai_production import call_agent
        ask = call_agent
    tpl_ids = [t['id'] for t in MOTION_TEMPLATES]
    prompt = (
        'You are a Senior Motion Graphics Designer for Manarah AI Video Studio PRO. '
        'Design an Arabic-first (or bilingual if requested) editable motion graphics scene. '
        'Return ONLY a JSON object with fields: '
        '{"name":"short project name","templateId":"one of ' + ','.join(tpl_ids) + '",'
        '"duration":6,'
        '"props":{"title":"...","subtitle":"...","badge":"...","items":["point 1","point 2","point 3"],'
        '"bgColor":"#0E1B2A","primaryColor":"#2EC4B6","accentColor":"#F4A261","textColor":"#FFFFFF","rtl":true}}. '
        'Do not use tools or file access. User request: ' + brief
    )
    data = ask(provider, prompt, model)
    tpl_id = data.get('templateId', 'educational-explainer')
    if tpl_id not in TEMPLATE_MAP:
        tpl_id = 'educational-explainer'
    dur = max(2.0, min(60.0, float(data.get('duration', duration_sec))))
    props = data.get('props') if isinstance(data.get('props'), dict) else {}
    return hyperframes_create_project(data.get('name', 'AI Motion Scene'), tpl_id, props, dur, preset, workspace)


def remotion_inspect(folder):
    """Inspect a Remotion workspace: discover compositions, dimensions, props and license notice."""
    root = Path(folder).resolve(strict=True)
    compositions = []
    for candidate in list(root.glob('src/**/*.tsx')) + list(root.glob('src/**/*.ts')):
        try:
            text = candidate.read_text(encoding='utf-8', errors='replace')
        except Exception:
            continue
        for m in re.finditer(r'<Composition\b([^>]+?)/?>', text, re.S):
            attrs = m.group(1)
            cid = re.search(r'id\s*=\s*["\']([^"\']+)["\']', attrs)
            if not cid:
                continue
            def _int_attr(k, d):
                mm = re.search(rf'{k}\s*=\s*\{{(\d+)\}}', attrs)
                return int(mm.group(1)) if mm else d
            compositions.append({
                'id': cid.group(1),
                'entry': str(candidate.relative_to(root)).replace('\\', '/'),
                'durationInFrames': _int_attr('durationInFrames', 120),
                'fps': _int_attr('fps', 30),
                'width': _int_attr('width', 1920),
                'height': _int_attr('height', 1080),
            })
    cli_installed = (root / 'node_modules' / '@remotion' / 'cli' / 'package.json').is_file()
    return {
        'folder': str(root),
        'cliInstalled': cli_installed,
        'compositions': compositions,
        'licenseNotice': 'Remotion uses the Remotion Company License: free for individuals and companies with up to 3 employees; commercial license required for larger organizations before commercial distribution.',
    }


def remotion_render_with_props(folder, entry, composition, output, props=None, progress=lambda s: None):
    """Render a Remotion composition with dynamic JSON --props passed safely via temp file."""
    out = new_output(output)
    root = Path(folder).resolve(strict=True)
    src = (root / entry).resolve(strict=True)
    if not src.is_relative_to(root) or not composition or composition.startswith('-'):
        raise ValueError('Invalid Remotion entry or composition ID')
    with tempfile.TemporaryDirectory(dir=out.parent, prefix='remotion-') as d:
        tmp = Path(d) / 'render.mp4'
        args = node_cli(root, '@remotion/cli') + ['render', str(src), composition, str(tmp)]
        if isinstance(props, dict) and props:
            pf = Path(d) / 'props.json'
            pf.write_text(json.dumps(props, ensure_ascii=False), encoding='utf-8')
            args += ['--props', str(pf)]
        progress(f'Remotion rendering composition {composition}')
        run(args, cwd=root, timeout=3600)
        return {
            **finalize(tmp, out),
            'engineMetadata': {
                'engine': 'remotion',
                'projectPath': str(root),
                'entry': entry,
                'composition': composition,
                'editableProps': props or {},
            },
        }
