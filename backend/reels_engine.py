"""After-Effects-Grade Viral Reels Engine:
- Word-by-word Arabic Karaoke Captions using bundled Cairo / Tajawal / IBM Plex Sans Arabic fonts
- Viral Transitions (Zoom Punch, Whip Pan Blur, RGB Glitch, Flash Burn, Camera Shake)
- Auto Sound Design integration (Whoosh / Pop / Riser / Impact / Glitch / Music Beds)
- Deterministic GSAP 3.15 + Canvas2D Particle + SVG Reels HTML Scene Builder (100% offline)"""
import base64
import html as html_mod
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from engine import ff, probe, duration, video_info, tool, run
from production import new_output, finalize, inspect_media
from timeline_bridge import EXTENDED_PRESETS, _ass_color, _ass_ts
from sfx_engine import ensure_sfx_library, fonts_dir, assets_root, apply_auto_sound_design
from captions import read_srt

VIRAL_CAPTION_STYLES = {
    'hormozi-gold': {
        'nameAr': 'أسلوب هورموزي الذهبي (كلمة بكلمة)',
        'nameEn': 'Hormozi Gold Pop',
        'font': 'Cairo',
        'primary': '#FFFFFF',
        'active': '#FFD166',
        'outline': '#080C14',
        'shadow': '#000000',
        'outlineWidth': 5,
    },
    'manarah-teal': {
        'nameAr': 'أسلوب منارة الفيروزي العصري',
        'nameEn': 'Manarah Modern Teal',
        'font': 'Cairo',
        'primary': '#F8FAFC',
        'active': '#2EC4B6',
        'outline': '#09131F',
        'shadow': '#04090F',
        'outlineWidth': 5,
    },
    'neon-cyber': {
        'nameAr': 'نيون سايبر السريع',
        'nameEn': 'Neon Cyber Glow',
        'font': 'Tajawal',
        'primary': '#FFFFFF',
        'active': '#38BDF8',
        'outline': '#0B0F26',
        'shadow': '#1E1B4B',
        'outlineWidth': 5,
    },
    'minimal-edu': {
        'nameAr': 'تعليمي هادئ للأخصائيين',
        'nameEn': 'Refined Educational',
        'font': 'IBM Plex Sans Arabic',
        'primary': '#F8FAFC',
        'active': '#F4A261',
        'outline': '#0F172A',
        'shadow': '#080C14',
        'outlineWidth': 4,
    },
}

VIRAL_TRANSITIONS = {
    'zoom_punch': {'xfade': 'zoomin', 'sfx': 'whoosh_deep', 'fx': 'flash', 'dur': 0.32, 'labelAr': 'زوم بانش سينمائي'},
    'whip_pan_left': {'xfade': 'slideleft', 'sfx': 'whoosh_fast', 'fx': 'blur', 'dur': 0.28, 'labelAr': 'ويب بان يسار سريع'},
    'whip_pan_right': {'xfade': 'slideright', 'sfx': 'whoosh_fast', 'fx': 'blur', 'dur': 0.28, 'labelAr': 'ويب بان يمين سريع'},
    'rgb_glitch': {'xfade': 'pixelize', 'sfx': 'glitch_digital', 'fx': 'glitch', 'dur': 0.26, 'labelAr': 'جليتش ألوان RGB'},
    'flash_burn': {'xfade': 'fadewhite', 'sfx': 'shutter_flash', 'fx': 'flash', 'dur': 0.30, 'labelAr': 'فلاش ضوئي حارق'},
    'camera_shake': {'xfade': 'fadeblack', 'sfx': 'impact_boom', 'fx': 'shake', 'dur': 0.28, 'labelAr': 'ضربة كاميرا مع اهتزاز'},
    'smooth_wipe': {'xfade': 'smoothleft', 'sfx': 'whoosh_fast', 'fx': 'none', 'dur': 0.35, 'labelAr': 'مسح انسيابي ناعم'},
    'circle_reveal': {'xfade': 'circleopen', 'sfx': 'whoosh_deep', 'fx': 'none', 'dur': 0.40, 'labelAr': 'كشف دائري عصري'},
}

VIRAL_REELS_TEMPLATES = [
    {
        'id': 'reels-hook-punch',
        'nameAr': 'هوك ريلز ناري (GSAP + جزيئات + نبض)',
        'nameEn': 'Viral Hook Punch (GSAP + Bokeh)',
        'duration': 3.5,
        'style': 'hook',
        'defaults': {
            'badge': 'انتبه لهذه المعلومة!',
            'title': '٣ أخطاء تؤخّر نطق طفلك دون أن تشعر',
            'subtitle': 'شاهد النهاية لتعرف الحل العملي خلال ٦٠ ثانية',
            'items': ['الخطأ الأول', 'الخطأ الثاني', 'الحل الذكي'],
            'metric': '87%',
            'bgColor': '#070D19',
            'primaryColor': '#2EC4B6',
            'accentColor': '#FFD166',
        },
    },
    {
        'id': 'reels-big-stat',
        'nameAr': 'عداد إحصائي سينمائي (دائرة SVG متحركة)',
        'nameEn': 'Animated Ring Stat Counter',
        'duration': 4.0,
        'style': 'stat',
        'defaults': {
            'badge': 'دراسة موثّقة',
            'title': 'تقدّم ملحوظ خلال ١٢ أسبوعاً',
            'subtitle': 'عند تطبيق جلسة منزلية هادئة ١٥ دقيقة يومياً',
            'items': ['الفهم اللغوي: 89%', 'التواصل البصري: 94%', 'المفردات الجديدة: 78%'],
            'metric': '89%',
            'bgColor': '#09111E',
            'primaryColor': '#38BDF8',
            'accentColor': '#F4A261',
        },
    },
    {
        'id': 'reels-3-secrets',
        'nameAr': 'بطاقات ٣ أسرار ثلاثية الأبعاد (Glassmorphism)',
        'nameEn': '3D Glass Cards List',
        'duration': 4.5,
        'style': 'cards',
        'defaults': {
            'badge': 'دليل منارة السريع',
            'title': 'كيف تجعل طفلك يكرّر الكلمة بحماس؟',
            'subtitle': 'طبّق هذه الخطوات الثلاث اليوم',
            'items': ['انزل لمستوى نظره وابتسم', 'استخدم كلمة واحدة واضحة وببطء', 'انتظر ٥ ثوانٍ ثم كافئ أي محاولة'],
            'metric': '3',
            'bgColor': '#0B1324',
            'primaryColor': '#2EC4B6',
            'accentColor': '#F59E0B',
        },
    },
    {
        'id': 'reels-split-compare',
        'nameAr': 'مقارنة صح / خطأ العصرية (Before / After)',
        'nameEn': 'Do vs Don’t Split Card',
        'duration': 4.0,
        'style': 'compare',
        'defaults': {
            'badge': 'الفرق الذهبي',
            'title': 'لا تسأل.. بل علّق!',
            'subtitle': 'أقوى قاعدة ذهبية في تنمية اللغة',
            'items': ['❌ ما هذا؟ قل سيارة! قل بسرعة!', '✅ واو! سيارة حمراء سريعة! بيب بيب!'],
            'metric': 'VS',
            'bgColor': '#0C111D',
            'primaryColor': '#34D399',
            'accentColor': '#FB7185',
        },
    },
    {
        'id': 'reels-kinetic-arabic',
        'nameAr': 'تايبوجرافي عربي حركي سريع (Kinetic)',
        'nameEn': 'Kinetic Arabic Typography',
        'duration': 3.5,
        'style': 'kinetic',
        'defaults': {
            'badge': 'منصة منارة',
            'title': 'كل كلمة صغيرة.. تصنع مستقبلاً كبيراً',
            'subtitle': 'اصبر · استمع · شجّع',
            'items': ['اصبر', 'استمع', 'شجّع'],
            'metric': '★',
            'bgColor': '#070B14',
            'primaryColor': '#FFD166',
            'accentColor': '#2EC4B6',
        },
    },
    {
        'id': 'reels-speech-pro',
        'nameAr': 'بطاقة نطق وتخاطب فاخرة بالتشكيل',
        'nameEn': 'Pro Speech Therapy Phoneme Card',
        'duration': 4.0,
        'style': 'speech',
        'defaults': {
            'badge': 'تدريب النطق اليومي',
            'title': 'مَخْرَجُ حَرْفِ السِّينِ (س)',
            'subtitle': 'انْطِقْ بِهُدُوءٍ مَعَ الإِيقَاعِ البَصَرِيِّ',
            'items': ['سَـ — سَمَكَة', 'سُـ — سُلَحْفَاة', 'سِـ — سِتَارَة'],
            'metric': 'س',
            'bgColor': '#0A1628',
            'primaryColor': '#38BDF8',
            'accentColor': '#FFD166',
        },
    },
]

VIRAL_TEMPLATE_MAP = {t['id']: t for t in VIRAL_REELS_TEMPLATES}


def _find_gsap_source():
    candidates = [
        Path(__file__).resolve().parent.parent / 'node_modules' / 'gsap' / 'dist' / 'gsap.min.js',
        assets_root() / 'vendor' / 'gsap.min.js',
    ]
    for c in candidates:
        if c.is_file():
            return c.read_text(encoding='utf-8', errors='replace')
    return ''


def _font_data_uri(filename):
    p = fonts_dir() / filename
    if p.is_file():
        b64 = base64.b64encode(p.read_bytes()).decode('ascii')
        return f'data:font/ttf;base64,{b64}'
    return ''


def build_viral_reels_html(template_id, props=None, width=1080, height=1920, dur=4.0):
    """Build an After-Effects-grade HTML5 + GSAP 3.15 + Canvas2D Particle + SVG Reels scene.
    100% self-contained & deterministic via window.__MANARAH_SEEK__(t) for 60fps offscreen capture."""
    tpl = VIRAL_TEMPLATE_MAP.get(template_id, VIRAL_REELS_TEMPLATES[0])
    merged = {**tpl['defaults'], **(props or {})}
    style_kind = tpl['style']
    is_portrait = height > width
    rtl = bool(merged.get('rtl', True))
    direction = 'rtl' if rtl else 'ltr'

    badge = html_mod.escape(str(merged.get('badge', '')))
    title = html_mod.escape(str(merged.get('title', '')))
    subtitle = html_mod.escape(str(merged.get('subtitle', '')))
    metric = html_mod.escape(str(merged.get('metric', '89%')))
    items = [html_mod.escape(str(x)) for x in (merged.get('items') or [])[:4]]
    bg = str(merged.get('bgColor', '#070D19'))
    primary = str(merged.get('primaryColor', '#2EC4B6'))
    accent = str(merged.get('accentColor', '#FFD166'))

    gsap_js = _find_gsap_source()
    cairo_uri = _font_data_uri('Cairo-Variable.ttf')
    tajawal_uri = _font_data_uri('Tajawal-ExtraBold.ttf')

    font_faces = ''
    if cairo_uri:
        font_faces += f"@font-face {{ font-family: 'CairoPro'; src: url('{cairo_uri}') format('truetype'); font-weight: 100 900; }}\n"
    if tajawal_uri:
        font_faces += f"@font-face {{ font-family: 'TajawalPro'; src: url('{tajawal_uri}') format('truetype'); font-weight: 800; }}\n"

    # Extract numeric target for animated ring/counter
    m_num = re.search(r'(\d+)', metric)
    target_num = int(m_num.group(1)) if m_num else 88
    pct_clamp = max(10, min(100, target_num))
    ring_circ = 2 * math.pi * 88
    ring_offset = ring_circ * (1 - pct_clamp / 100.0)

    # Split title words for GSAP staggered kinetic word pop
    title_words = [w for w in title.split(' ') if w]
    words_html = ' '.join(f'<span class="kword"><span class="kword-in">{w}</span></span>' for w in title_words)

    if style_kind == 'stat':
        center_block = f'''
        <div class="ring-wrap">
          <svg class="ring-svg" viewBox="0 0 210 210">
            <defs>
              <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="{primary}" />
                <stop offset="100%" stop-color="{accent}" />
              </linearGradient>
            </defs>
            <circle cx="105" cy="105" r="88" class="ring-bg"/>
            <circle cx="105" cy="105" r="88" class="ring-fg" stroke="url(#ringGrad)"
              stroke-dasharray="{ring_circ:.1f}" stroke-dashoffset="{ring_circ:.1f}" data-target-offset="{ring_offset:.1f}"/>
          </svg>
          <div class="ring-val" data-target="{target_num}">0%</div>
        </div>
        '''
    elif style_kind == 'compare' and len(items) >= 2:
        center_block = f'''
        <div class="compare-grid">
          <div class="cmp-card bad"><div class="cmp-tag">تجنّب</div><p>{items[0]}</p></div>
          <div class="cmp-card good"><div class="cmp-tag">البديل الذكي</div><p>{items[1]}</p></div>
        </div>
        '''
    elif style_kind == 'speech':
        pills = ''.join(f'<div class="glass-card speech-pill"><span class="orb-num">{i+1}</span><span>{it}</span></div>' for i, it in enumerate(items))
        center_block = f'<div class="phoneme-hero">{metric}</div><div class="cards-stack">{pills}</div>'
    else:
        cards = []
        for i, it in enumerate(items):
            m = re.search(r'(\d{1,3})\s*%', it)
            bar = f'<div class="stat-bar"><div class="stat-fill" data-pct="{min(100, int(m.group(1)))}"></div></div>' if m else ''
            cards.append(f'<div class="glass-card"><span class="orb-num">{i+1}</span><div class="gc-body"><div class="gc-txt">{it}</div>{bar}</div></div>')
        center_block = f'<div class="cards-stack">{"".join(cards)}</div>'

    doc = f"""<!doctype html>
<html lang="{'ar' if rtl else 'en'}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src data:; img-src data:;">
<style>
{font_faces}
:root {{ --bg: {bg}; --primary: {primary}; --accent: {accent}; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: 100%; height: 100%; overflow: hidden;
  background: var(--bg); color: #F8FAFC;
  font-family: 'CairoPro', 'TajawalPro', 'Segoe UI', Tahoma, Arial, sans-serif;
  direction: {direction};
}}
canvas#bgfx {{ position: fixed; inset: 0; width: 100%; height: 100%; z-index: 0; }}
.progress-top {{
  position: fixed; top: 0; left: 0; height: 8px; width: 0%; z-index: 20;
  background: linear-gradient(90deg, var(--primary), var(--accent));
  box-shadow: 0 0 22px var(--primary);
}}
.frame-glow {{
  position: fixed; inset: 26px; border-radius: 34px; z-index: 1; pointer-events: none;
  border: 2px solid rgba(255,255,255,0.08);
  box-shadow: inset 0 0 90px rgba(46,196,182,0.09);
}}
.stage {{
  position: relative; z-index: 5; width: 100%; height: 100%;
  display: flex; flex-direction: column; justify-content: center; align-items: center;
  text-align: center; padding: {'90px 64px 245px' if is_portrait else '64px 110px'};
  gap: {'28px' if is_portrait else '22px'};
}}
.badge {{
  display: inline-flex; align-items: center; gap: 12px;
  padding: {'14px 32px' if is_portrait else '10px 26px'}; border-radius: 999px;
  background: linear-gradient(135deg, rgba(46,196,182,0.22), rgba(255,209,102,0.14));
  border: 2px solid var(--primary); color: var(--accent);
  font-weight: 800; font-size: {'32px' if is_portrait else '24px'};
  box-shadow: 0 12px 38px rgba(0,0,0,0.45), 0 0 26px rgba(46,196,182,0.28);
}}
.badge-dot {{ width: 14px; height: 14px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 14px var(--accent); }}
h1 {{
  font-size: {'74px' if is_portrait else '64px'}; font-weight: 900; line-height: 1.24;
  letter-spacing: -0.5px; max-width: 96%;
  text-shadow: 0 14px 40px rgba(0,0,0,0.65);
}}
.kword {{ display: inline-block; overflow: hidden; vertical-align: bottom; padding: 0 6px; }}
.kword-in {{ display: inline-block; }}
.kword:nth-child(2) .kword-in, .kword:nth-child(5) .kword-in {{
  background: linear-gradient(90deg, var(--primary), var(--accent));
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}}
.sub {{
  font-size: {'36px' if is_portrait else '28px'}; font-weight: 600; color: #CBD5E1;
  max-width: 90%; line-height: 1.45;
}}
.cards-stack {{
  width: 100%; max-width: {'920px' if is_portrait else '1200px'};
  display: grid; gap: {'20px' if is_portrait else '16px'};
  grid-template-columns: {'1fr' if is_portrait else 'repeat(auto-fit, minmax(280px, 1fr))'};
  margin-top: 8px;
}}
.glass-card {{
  display: flex; align-items: center; gap: 22px; text-align: start;
  padding: {'26px 30px' if is_portrait else '20px 24px'}; border-radius: 26px;
  background: linear-gradient(135deg, rgba(255,255,255,0.10), rgba(255,255,255,0.03));
  border: 1.5px solid rgba(255,255,255,0.16);
  box-shadow: 0 22px 50px rgba(0,0,0,0.45);
}}
.orb-num {{
  width: {'62px' if is_portrait else '48px'}; height: {'62px' if is_portrait else '48px'};
  border-radius: 18px; flex-shrink: 0;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  color: #061019; font-weight: 900; font-size: {'32px' if is_portrait else '24px'};
  display: grid; place-items: center;
  box-shadow: 0 8px 24px rgba(46,196,182,0.4);
}}
.gc-body {{ flex: 1; display: flex; flex-direction: column; gap: 10px; }}
.gc-txt {{ font-size: {'34px' if is_portrait else '25px'}; font-weight: 800; color: #FFFFFF; }}
.stat-bar {{ width: 100%; height: 14px; border-radius: 99px; background: rgba(255,255,255,0.12); overflow: hidden; }}
.stat-fill {{ width: 0%; height: 100%; border-radius: 99px; background: linear-gradient(90deg, var(--primary), var(--accent)); }}
.ring-wrap {{ position: relative; width: {'340px' if is_portrait else '230px'}; height: {'340px' if is_portrait else '230px'}; display: grid; place-items: center; }}
.ring-svg {{ width: 100%; height: 100%; transform: rotate(-90deg); }}
.ring-bg {{ fill: none; stroke: rgba(255,255,255,0.10); stroke-width: 16; }}
.ring-fg {{ fill: none; stroke-width: 16; stroke-linecap: round; filter: drop-shadow(0 0 16px var(--primary)); }}
.ring-val {{ position: absolute; font-size: {'78px' if is_portrait else '54px'}; font-weight: 900; color: var(--accent); }}
.compare-grid {{ width: 100%; max-width: 920px; display: grid; grid-template-columns: {'1fr' if is_portrait else '1fr 1fr'}; gap: 24px; }}
.cmp-card {{ padding: 30px; border-radius: 26px; text-align: start; font-size: {'34px' if is_portrait else '26px'}; font-weight: 800; box-shadow: 0 20px 50px rgba(0,0,0,0.5); }}
.cmp-card.bad {{ background: rgba(244,63,94,0.14); border: 2px solid #fb7185; }}
.cmp-card.good {{ background: rgba(52,211,153,0.15); border: 2px solid #34d399; }}
.cmp-tag {{ display: inline-block; font-size: 22px; padding: 6px 16px; border-radius: 99px; margin-bottom: 14px; background: rgba(0,0,0,0.4); }}
.phoneme-hero {{
  width: {'210px' if is_portrait else '150px'}; height: {'210px' if is_portrait else '150px'};
  border-radius: 42px; display: grid; place-items: center;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  color: #061019; font-size: {'118px' if is_portrait else '84px'}; font-weight: 900;
  box-shadow: 0 22px 60px rgba(56,189,248,0.45);
}}
.brand-footer {{
  position: fixed; bottom: 44px; left: 50%; transform: translateX(-50%); z-index: 10;
  font-size: {'24px' if is_portrait else '19px'}; font-weight: 700; color: rgba(248,250,252,0.65);
  letter-spacing: 1px;
}}
</style>
</head>
<body data-width="{width}" data-height="{height}" data-duration="{dur:.3f}" data-fps="30">
  <canvas id="bgfx" width="{width}" height="{height}"></canvas>
  <div class="progress-top" id="ptop"></div>
  <div class="frame-glow"></div>
  <main class="stage">
    {f'<div class="badge"><span class="badge-dot"></span><span>{badge}</span></div>' if badge else ''}
    <h1>{words_html}</h1>
    {f'<p class="sub">{subtitle}</p>' if subtitle else ''}
    {center_block}
  </main>
  <div class="brand-footer">MANARAH STUDIO PRO · منارة</div>
<script>{gsap_js}</script>
<script>
(function() {{
  var W = {width}, H = {height}, DUR = {dur:.3f};
  var canvas = document.getElementById('bgfx');
  var ctx = canvas.getContext('2d');
  var particles = [];
  for (var i = 0; i < 36; i++) {{
    particles.push({{
      x: ((i * 197.3) % 1000) / 1000,
      y: ((i * 353.7) % 1000) / 1000,
      r: 4 + (i % 7) * 5,
      sp: 0.04 + (i % 5) * 0.018,
      ph: i * 0.7,
      col: i % 2 === 0 ? '{primary}' : '{accent}'
    }});
  }}
  function drawBg(t) {{
    ctx.clearRect(0, 0, W, H);
    // Animated dual cinema light-leak radial glow
    var gx1 = W * (0.22 + 0.14 * Math.sin(t * 0.9));
    var gy1 = H * (0.18 + 0.08 * Math.cos(t * 0.7));
    var g1 = ctx.createRadialGradient(gx1, gy1, 10, gx1, gy1, W * 0.75);
    g1.addColorStop(0, '{primary}44');
    g1.addColorStop(1, 'transparent');
    ctx.fillStyle = g1;
    ctx.fillRect(0, 0, W, H);

    var gx2 = W * (0.78 + 0.12 * Math.cos(t * 0.8));
    var gy2 = H * (0.82 + 0.08 * Math.sin(t * 0.6));
    var g2 = ctx.createRadialGradient(gx2, gy2, 10, gx2, gy2, W * 0.65);
    g2.addColorStop(0, '{accent}33');
    g2.addColorStop(1, 'transparent');
    ctx.fillStyle = g2;
    ctx.fillRect(0, 0, W, H);

    // Subtle geometric cyber grid
    ctx.strokeStyle = 'rgba(255,255,255,0.035)';
    ctx.lineWidth = 1;
    var step = 90;
    var yShift = (t * 24) % step;
    for (var x = 0; x < W; x += step) {{ ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }}
    for (var y = yShift; y < H; y += step) {{ ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }}

    // Floating bokeh particles
    for (var j = 0; j < particles.length; j++) {{
      var p = particles[j];
      var px = (p.x * W + Math.sin(t * 1.1 + p.ph) * 45 + W) % W;
      var py = ((p.y - t * p.sp) * H % H + H) % H;
      ctx.globalAlpha = 0.16 + 0.14 * Math.sin(t * 2.2 + p.ph);
      ctx.fillStyle = p.col;
      ctx.beginPath();
      ctx.arc(px, py, p.r, 0, Math.PI * 2);
      ctx.fill();
    }}
    ctx.globalAlpha = 1;
  }}

  var tl = window.gsap ? gsap.timeline({{ paused: true }}) : null;
  if (tl) {{
    tl.from('.badge', {{ y: -40, opacity: 0, scale: 0.78, duration: 0.55, ease: 'back.out(1.8)' }}, 0.08);
    tl.from('.kword-in', {{ yPercent: 120, opacity: 0, duration: 0.52, stagger: 0.065, ease: 'power4.out' }}, 0.18);
    tl.from('.sub', {{ y: 26, opacity: 0, duration: 0.5, ease: 'power3.out' }}, 0.52);
    tl.from('.glass-card, .cmp-card', {{ y: 48, opacity: 0, scale: 0.92, duration: 0.55, stagger: 0.16, ease: 'back.out(1.5)' }}, 0.72);
    tl.from('.phoneme-hero', {{ scale: 0.3, rotation: -14, opacity: 0, duration: 0.65, ease: 'elastic.out(1, 0.55)' }}, 0.55);
    var ring = document.querySelector('.ring-fg');
    if (ring) {{
      var toff = parseFloat(ring.getAttribute('data-target-offset') || '0');
      tl.to(ring, {{ strokeDashoffset: toff, duration: 1.35, ease: 'power3.out' }}, 0.55);
    }}
    var rval = document.querySelector('.ring-val');
    if (rval) {{
      var obj = {{ v: 0 }}, tgt = parseInt(rval.getAttribute('data-target') || '88', 10);
      tl.to(obj, {{ v: tgt, duration: 1.35, ease: 'power2.out', onUpdate: function(){{ rval.textContent = Math.round(obj.v) + '%'; }} }}, 0.55);
    }}
    document.querySelectorAll('.stat-fill').forEach(function(el, idx) {{
      tl.to(el, {{ width: (el.getAttribute('data-pct') || '80') + '%', duration: 0.9, ease: 'power3.out' }}, 0.95 + idx * 0.18);
    }});
    tl.to('.stage', {{ scale: 1.03, duration: DUR, ease: 'none' }}, 0);
    tl.to('.stage', {{ opacity: 0, y: -24, duration: 0.32, ease: 'power2.in' }}, Math.max(0.5, DUR - 0.34));
  }}

  var ptop = document.getElementById('ptop');
  function seek(t) {{
    var clamped = Math.max(0, Math.min(DUR, t));
    drawBg(clamped);
    if (tl) tl.time(clamped);
    if (ptop) ptop.style.width = ((clamped / DUR) * 100).toFixed(2) + '%';
  }}
  window.__MANARAH_SEEK__ = seek;
  window.__MANARAH_READY__ = true;
  seek(0.95);
  var start = performance.now();
  function raf(now) {{
    if (!window.__MANARAH_CAPTURE__) {{
      seek(((now - start) / 1000) % DUR);
      requestAnimationFrame(raf);
    }}
  }}
  requestAnimationFrame(raf);
}})();
</script>
</body>
</html>"""
    return doc


def build_viral_captions_ass(cues, width=1080, height=1920, style_id='hormozi-gold', words_per_chunk=3):
    """Generate Word-by-Word Highlighted Arabic Reels ASS captions using bundled Cairo/Tajawal font."""
    st = VIRAL_CAPTION_STYLES.get(style_id, VIRAL_CAPTION_STYLES['hormozi-gold'])
    font_name = st['font']
    sz = max(46, int(min(width, height) * 0.068))
    c_prim = _ass_color(st['primary'], 0)
    c_act = _ass_color(st['active'], 0)
    c_out = _ass_color(st['outline'], 0)
    c_shd = _ass_color(st['shadow'], 90)
    margin_v = int(height * 0.085)

    lines = [
        '[Script Info]',
        'ScriptType: v4.00+',
        f'PlayResX: {width}',
        f'PlayResY: {height}',
        'WrapStyle: 0',
        '[V4+ Styles]',
        'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
        f'Style: ViralCap,{font_name},{sz},{c_prim},{c_act},{c_out},{c_shd},-1,0,0,0,100,100,0,0,1,{st["outlineWidth"]},3,2,54,54,{margin_v},1',
        '[Events]',
        'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
    ]

    for cue in cues:
        a, b = float(cue['start']), float(cue['end'])
        raw = str(cue['text']).replace('\\', ' ').replace('{', '(').replace('}', ')').replace('\n', ' ').strip()
        words = [w for w in raw.split() if w]
        if not words or b <= a:
            continue
        chunks = [words[i:i + words_per_chunk] for i in range(0, len(words), words_per_chunk)]
        total_words = len(words)
        cursor = a
        for chunk in chunks:
            chunk_dur = (b - a) * (len(chunk) / total_words)
            word_dur = chunk_dur / max(1, len(chunk))
            for wi in range(len(chunk)):
                ws = cursor + wi * word_dur
                we = min(b, ws + word_dur)
                if we - ws < 0.04:
                    continue
                rendered_words = []
                for j, w in enumerate(chunk):
                    if j == wi:
                        rendered_words.append(f'{{\\1c{c_act}\\fscx114\\fscy114\\t(0,110,\\fscx100\\fscy100)}}{w}{{\\1c{c_prim}}}')
                    else:
                        rendered_words.append(w)
                text_line = '\u202B' + ' '.join(rendered_words) + '\u202C'
                pop = '{\\fscx88\\fscy88\\t(0,95,\\fscx100\\fscy100)}' if wi == 0 else ''
                lines.append(f'Dialogue: 3,{_ass_ts(ws)},{_ass_ts(we)},ViralCap,,0,0,0,,{pop}{text_line}')
            cursor += chunk_dur

    return '\n'.join(lines) + '\n'


def assemble_viral_reel(scene_clips, output, captions=None, caption_style='hormozi-gold', transitions=None, music_bed='ambient_reels_beat', music_volume=0.14, auto_sfx=True, film_grain=True, width=1080, height=1920, fps=30, progress=lambda s: None):
    """Assemble multiple scene clips with Viral Transitions + RGB Glitch/Flash/Blur +
    Word-by-Word Arabic Captions (bundled Cairo font) + Auto Sound Design SFX + -14 LUFS mastering!"""
    if not scene_clips:
        raise ValueError('At least one scene clip is required')
    out = new_output(output)
    tr_list = transitions or ['zoom_punch', 'whip_pan_left', 'rgb_glitch', 'flash_burn']
    ensure_sfx_library()

    with tempfile.TemporaryDirectory(dir=out.parent, prefix='viral-reel-') as tmp:
        root = Path(tmp)
        norm_clips = []
        durs = []
        for i, sc in enumerate(scene_clips):
            src = Path(sc).resolve(strict=True)
            info = video_info(src)
            has_a = any(s['codec_type'] == 'audio' for s in info['streams'])
            d = duration(info)
            nc = root / f'norm_{i:02}.mp4'
            args = ['-i', str(src)]
            if not has_a:
                args += ['-f', 'lavfi', '-t', f'{d:.3f}', '-i', 'anullsrc=r=48000:cl=stereo']
            vf = f'scale={width}:{height}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={width}:{height},setsar=1,fps={fps}'
            if film_grain:
                vf += ',noise=alls=3:allf=t'
            ff(args + [
                '-map', '0:v:0', '-map', '0:a:0' if has_a else '1:a:0',
                '-vf', vf, '-af', 'aresample=48000',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-ar', '48000', '-ac', '2', str(nc),
            ])
            norm_clips.append(nc)
            durs.append(duration(probe(nc)))

        sfx_events = []
        if auto_sfx:
            sfx_events.append({'sfx': 'impact_boom', 'time': 0.05, 'volume': 0.55})
            sfx_events.append({'sfx': 'pop_bubble', 'time': 0.35, 'volume': 0.45})

        joined = root / 'joined.mp4'
        if len(norm_clips) == 1:
            shutil.copyfile(norm_clips[0], joined)
        else:
            progress('Applying Viral Reels Transitions (Zoom Punch / Whip Pan / RGB Glitch / Flash)')
            targs = []
            for nc in norm_clips:
                targs += ['-i', str(nc)]
            vf_parts = []
            af_parts = []
            cur_v = '0:v:0'
            cur_a = '0:a:0'
            cur_len = durs[0]
            glitch_windows = []
            flash_windows = []

            for i in range(1, len(norm_clips)):
                tname = tr_list[(i - 1) % len(tr_list)]
                spec = VIRAL_TRANSITIONS.get(tname, VIRAL_TRANSITIONS['zoom_punch'])
                td = min(spec['dur'], cur_len * 0.4, durs[i] * 0.4)
                offset = max(0.0, cur_len - td)
                vf_parts.append(f'[{cur_v}][{i}:v:0]xfade=transition={spec["xfade"]}:duration={td:.3f}:offset={offset:.3f}[xv{i}]')
                af_parts.append(f'[{cur_a}][{i}:a:0]acrossfade=d={td:.3f}:c1=tri:c2=tri[xa{i}]')
                cur_v, cur_a = f'xv{i}', f'xa{i}'
                if spec['fx'] == 'glitch':
                    glitch_windows.append((max(0.0, offset - 0.05), offset + td + 0.08))
                elif spec['fx'] == 'flash':
                    flash_windows.append((max(0.0, offset + td * 0.2), offset + td * 0.85))
                if auto_sfx:
                    sfx_events.append({'sfx': spec['sfx'], 'time': max(0.0, offset - 0.06), 'volume': 0.62})
                    sfx_events.append({'sfx': 'pop_soft', 'time': offset + td + 0.25, 'volume': 0.38})
                cur_len = offset + durs[i]

            # Add chromatic aberration RGB split on glitch transitions & exposure flash on flash/zoom transitions
            post_fx = []
            if glitch_windows:
                cond = '+'.join(f'between(t\\,{a:.3f}\\,{b:.3f})' for a, b in glitch_windows)
                post_fx.append(f"rgbashift=rh=-12:bh=12:rv=3:enable='{cond}'")
            if flash_windows:
                cond = '+'.join(f'between(t\\,{a:.3f}\\,{b:.3f})' for a, b in flash_windows)
                post_fx.append(f"eq=brightness=0.22:saturation=1.18:enable='{cond}'")
            if post_fx:
                vf_parts.append(f'[{cur_v}]' + ','.join(post_fx) + '[vfx]')
                cur_v = 'vfx'

            ff(targs + [
                '-filter_complex', ';'.join(vf_parts + af_parts),
                '-map', f'[{cur_v}]', '-map', f'[{cur_a}]',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-ar', '48000', '-ac', '2', str(joined),
            ])

        # Burn in Word-by-Word Arabic Reels Captions using bundled Cairo/Tajawal font!
        captioned = root / 'captioned.mp4'
        cue_list = []
        if isinstance(captions, str) and Path(captions).is_file():
            cue_list = read_srt(captions)
        elif isinstance(captions, list):
            cue_list = captions

        if cue_list:
            progress(f'Burning Word-by-Word Arabic Reels Captions ({caption_style}, Cairo font)')
            ass_text = build_viral_captions_ass(cue_list, width, height, caption_style)
            (root / 'viral_caps.ass').write_text(ass_text, encoding='utf-8')
            fdir = str(fonts_dir().resolve()).replace('\\', '/').replace(':', '\\:')
            ff([
                '-i', str(joined),
                '-vf', f"ass=viral_caps.ass:fontsdir='{fdir}'",
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                '-c:a', 'copy', str(captioned),
            ], root)
            if auto_sfx:
                for c in cue_list[:10]:
                    sfx_events.append({'sfx': 'pop_bubble', 'time': float(c['start']), 'volume': 0.28})
        else:
            shutil.copyfile(joined, captioned)

        # Mix Auto Sound Design SFX + modern Reels musical bed
        final_mixed = root / 'final_reel.mp4'
        if auto_sfx or (music_bed and music_bed != 'none'):
            apply_auto_sound_design(captioned, sfx_events, final_mixed, music_bed=music_bed, music_volume=music_volume, progress=progress)
        else:
            shutil.copyfile(captioned, final_mixed)

        # Master to Reels/TikTok -14 LUFS target
        mastered = root / 'mastered_reel.mp4'
        ff([
            '-i', str(final_mixed),
            '-map', '0:v:0', '-map', '0:a:0',
            '-c:v', 'copy',
            '-af', 'loudnorm=I=-14:TP=-1.0:LRA=9',
            '-c:a', 'aac', '-ar', '48000', '-b:a', '192k', '-movflags', '+faststart',
            str(mastered),
        ])
        res = finalize(mastered, out)
        return {
            **res,
            'width': width,
            'height': height,
            'captionStyle': caption_style,
            'sfxEvents': len(sfx_events),
            'transitions': tr_list,
            'review': inspect_media(out),
        }
