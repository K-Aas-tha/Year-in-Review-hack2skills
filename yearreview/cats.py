"""Original hand-drawn SVG cats used as decoration (no external images)."""
import base64

PEEK = """<svg viewBox="0 0 220 130" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
 <g fill="#f4f1ea" stroke="#2a2438" stroke-width="3" stroke-linejoin="round">
  <path d="M52 62 L44 14 L88 40 Z"/><path d="M168 62 L176 14 L132 40 Z"/>
  <ellipse cx="110" cy="80" rx="72" ry="56"/>
 </g>
 <path d="M54 30 L76 44" stroke="#ffb3c7" stroke-width="7" stroke-linecap="round"/>
 <path d="M166 30 L144 44" stroke="#ffb3c7" stroke-width="7" stroke-linecap="round"/>
 <g fill="#2a2438"><ellipse cx="84" cy="76" rx="9" ry="11"/><ellipse cx="136" cy="76" rx="9" ry="11"/></g>
 <g fill="#fff"><circle cx="87" cy="72" r="3"/><circle cx="139" cy="72" r="3"/></g>
 <path d="M104 92 L116 92 L110 99 Z" fill="#ff8fb0"/>
 <path d="M110 99 Q103 107 96 103 M110 99 Q117 107 124 103" fill="none" stroke="#2a2438" stroke-width="2.5" stroke-linecap="round"/>
 <g stroke="#2a2438" stroke-width="1.8" stroke-linecap="round"><path d="M70 92 L34 86"/><path d="M70 98 L34 102"/><path d="M150 92 L186 86"/><path d="M150 98 L186 102"/></g>
 <ellipse cx="74" cy="90" rx="9" ry="5" fill="#ffc2d4" opacity=".7"/><ellipse cx="146" cy="90" rx="9" ry="5" fill="#ffc2d4" opacity=".7"/>
 <g fill="#f4f1ea" stroke="#2a2438" stroke-width="3"><ellipse cx="62" cy="128" rx="22" ry="12"/><ellipse cx="158" cy="128" rx="22" ry="12"/></g>
</svg>"""

SLEEP = """<svg viewBox="0 0 200 110" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
 <g fill="#f4f1ea" stroke="#2a2438" stroke-width="3" stroke-linejoin="round">
  <path d="M30 88 Q24 40 92 38 Q170 34 172 84 Q172 100 100 100 Q36 100 30 88 Z"/>
  <path d="M150 92 Q186 92 182 70 Q178 56 166 62" fill="none"/>
  <path d="M46 52 L44 26 L66 42 Z"/><path d="M84 42 L92 20 L100 44 Z"/>
  <ellipse cx="72" cy="66" rx="34" ry="26"/>
 </g>
 <g fill="none" stroke="#2a2438" stroke-width="2.5" stroke-linecap="round">
  <path d="M56 66 Q62 71 68 66"/><path d="M78 66 Q84 71 90 66"/></g>
 <path d="M70 76 L76 76 L73 80 Z" fill="#ff8fb0"/>
 <g fill="#b9a6ff" font-family="Fraunces,serif" font-weight="700"><text x="120" y="34" font-size="18">z</text><text x="136" y="20" font-size="13">z</text><text x="148" y="10" font-size="9">z</text></g>
</svg>"""

WALK = """<svg viewBox="0 0 120 70" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
 <g fill="#f4f1ea" stroke="#2a2438" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round">
  <path d="M100 30 Q118 14 110 6" fill="none"/>
  <ellipse cx="66" cy="38" rx="34" ry="16"/>
  <path d="M40 46 L38 64"/><path d="M52 50 L54 64"/><path d="M80 50 L78 64"/><path d="M92 46 L96 64"/>
  <circle cx="30" cy="28" r="16"/><path d="M18 18 L18 4 L28 14 Z"/><path d="M36 13 L44 2 L44 18 Z"/>
 </g>
 <g fill="#2a2438"><circle cx="24" cy="27" r="2.2"/><circle cx="34" cy="27" r="2.2"/></g>
 <path d="M27 33 L31 33 L29 36 Z" fill="#ff8fb0"/>
</svg>"""

PAW = """<svg xmlns="http://www.w3.org/2000/svg" width="140" height="140" viewBox="0 0 140 140">
 <g fill="#ffffff" opacity="0.035" transform="rotate(-18 40 40)">
  <ellipse cx="40" cy="48" rx="11" ry="9"/><circle cx="27" cy="34" r="4.5"/><circle cx="36" cy="28" r="4.5"/>
  <circle cx="46" cy="28" r="4.5"/><circle cx="54" cy="34" r="4.5"/></g>
 <g fill="#ffffff" opacity="0.03" transform="rotate(20 100 105)">
  <ellipse cx="100" cy="112" rx="11" ry="9"/><circle cx="87" cy="98" r="4.5"/><circle cx="96" cy="92" r="4.5"/>
  <circle cx="106" cy="92" r="4.5"/><circle cx="114" cy="98" r="4.5"/></g>
</svg>"""


def paw_background_css() -> str:
    data = base64.b64encode(PAW.encode()).decode()
    return f"url('data:image/svg+xml;base64,{data}')"
