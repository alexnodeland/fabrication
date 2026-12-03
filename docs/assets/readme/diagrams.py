"""The README's two diagrams, as animated SVG in a light and a dark version each.

    python3 -I docs/assets/readme/diagrams.py           # write how-*.svg and print-*.svg beside this script
    python3 -I docs/assets/readme/diagrams.py --check   # fail if the committed files differ from what this writes

GitHub's apps don't draw Mermaid, so the README shows these instead. They are tall and narrow, with large text, so a
phone shows them at a readable size. The animation is SMIL and CSS inside the SVG (an image can't run scripts); with
reduced motion asked for, the moving parts are hidden and the drawing stands still.
"""

import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# The banner's palettes: blue against orange, never red against green.
THEMES = {
    "light": {"bg": "#F4F6F7", "ink": "#22303A", "muted": "#5F6E79", "blue": "#0A6F9A", "orange": "#C4461A",
              "panel": "#FFFFFF", "fill": "#DDE7ED", "rule": "#9AA9B3", "glow": "#CFE3EE", "warm": "#F6DED2"},
    "dark": {"bg": "#0E1419", "ink": "#D7E0E6", "muted": "#93A2AD", "blue": "#4FB0DB", "orange": "#F0874F",
             "panel": "#16202A", "fill": "#24323C", "rule": "#4D6575", "glow": "#1D3A4A", "warm": "#3A2A22"},
}
CYCLE = 8.0  # seconds, the first diagram's loop


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=20, weight=400, fill="ink", anchor="middle", font=SANS, cls=""):
    c = ' class="%s"' % cls if cls else ""
    return ('<text x="%g" y="%g" font-family="%s" font-size="%g" font-weight="%d" fill="{%s}" text-anchor="%s"%s>%s</text>'
            % (x, y, font, size, weight, fill, anchor, c, esc(s)))


def lengths(points):
    segs = [math.dist(a, b) for a, b in zip(points, points[1:])]
    total = sum(segs)
    out, acc = [0.0], 0.0
    for s in segs:
        acc += s
        out.append(acc / total)
    return out


def path(points):
    return "M" + " L".join("%g,%g" % p for p in points)


def svg(w, h, title, desc, body, extra_css=""):
    css = (".flow{stroke-dasharray:2 9;stroke-linecap:round;animation:flow 1.1s linear infinite}"
           "@keyframes flow{from{stroke-dashoffset:11}to{stroke-dashoffset:0}}"
           "@media (prefers-reduced-motion: reduce){.flow{animation:none}.motion{display:none}}" + extra_css)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" '
            'aria-labelledby="title desc">\n<title id="title">%s</title>\n<desc id="desc">%s</desc>\n'
            '<style>%s</style>\n<defs>\n'
            '  <marker id="arr" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            '<path d="M1,1 L9,5 L1,9" fill="none" stroke="{muted}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></marker>\n'
            '</defs>\n<rect width="%d" height="%d" rx="24" fill="{bg}"/>\n%s\n</svg>\n') % (
        w, h, w, h, esc(title), esc(desc), css, w, h, body)


# -- 1. How it fits together ------------------------------------------------------------------------------------------

def how():
    W, H = 760, 830
    b = []
    # You, and the line to Claude Code
    b.append('<rect x="305" y="26" width="150" height="54" rx="27" fill="{panel}" stroke="{ink}" stroke-width="2"/>')
    b.append(text(380, 62, "You", 26, 700))
    b.append('<line class="flow" x1="380" y1="84" x2="380" y2="146" stroke="{muted}" stroke-width="2.5" marker-start="url(#arr)" marker-end="url(#arr)"/>')
    b.append(text(398, 112, "asks", 19, 400, "muted", "start"))
    b.append(text(398, 136, "approves each send", 19, 600, "muted", "start", cls="consent"))
    b.append('<text x="398" y="136" font-family="%s" font-size="19" font-weight="600" fill="{orange}" text-anchor="start" '
             'opacity="0" class="motion">approves each send<animate attributeName="opacity" dur="%gs" repeatCount="indefinite" '
             'values="0;0;1;1;0;0" keyTimes="0;0.14;0.17;0.32;0.35;1"/></text>' % (SANS, CYCLE))
    # Claude Code
    b.append('<rect x="150" y="150" width="460" height="96" rx="16" fill="{panel}" stroke="{ink}" stroke-width="2"/>')
    b.append('<rect x="150" y="150" width="460" height="96" rx="16" fill="none" stroke="{orange}" stroke-width="3" opacity="0" class="motion">'
             '<animate attributeName="opacity" dur="%gs" repeatCount="indefinite" values="0;0;1;1;0;0" keyTimes="0;0.14;0.17;0.32;0.35;1"/></rect>' % CYCLE)
    b.append(text(380, 192, "Claude Code", 30, 700))
    b.append(text(380, 224, "with the plugin's 18 skills", 20, 400, "muted"))

    # Left: the print guard, then the shell
    b.append('<line class="flow" x1="205" y1="246" x2="205" y2="292" stroke="{muted}" stroke-width="2.5" marker-end="url(#arr)"/>')
    b.append('<polygon points="70,330 94,296 316,296 340,330 316,364 94,364" fill="{warm}" stroke="{orange}" stroke-width="2"/>')
    b.append(text(205, 326, "print guard", 22, 700, "orange"))
    b.append(text(205, 351, "reads each shell command", 17, 400, "muted"))
    b.append('<path d="M302,316 l7,8 l13,-16" fill="none" stroke="{orange}" stroke-width="3.5" stroke-linecap="round" '
             'stroke-linejoin="round" opacity="0" class="motion"><animate attributeName="opacity" dur="%gs" repeatCount="indefinite" '
             'values="0;0;1;1;0;0" keyTimes="0;0.62;0.64;0.74;0.77;1"/></path>' % CYCLE)
    b.append('<line class="flow" x1="205" y1="364" x2="205" y2="400" stroke="{muted}" stroke-width="2.5" marker-end="url(#arr)"/>')
    b.append('<rect x="50" y="404" width="310" height="200" rx="16" fill="{panel}" stroke="{ink}" stroke-width="2"/>')
    b.append(text(205, 442, "the shell", 26, 700))
    for i, line in enumerate(("freecadcmd builds", "blender -b renders", "Bambu Studio's CLI slicer", "the helper scripts")):
        b.append(text(205, 478 + i * 30, line, 19, 400, "muted"))

    # Right: a bus down to the four MCP servers, each driving its app
    b.append(text(420, 282, "MCP SERVERS", 15, 700, "muted", "start"))
    b.append('<line class="flow" x1="405" y1="246" x2="405" y2="632" stroke="{muted}" stroke-width="2.5"/>')
    cards = [("freecad", "FreeCAD", "with its MCP add-on"), ("blender", "Blender", "headless or open"),
             ("cadcraft", "CADCraft", "a headless session"), ("bambu-studio", "Bambu Studio", "its own window")]
    for i, (srv, app, sub) in enumerate(cards):
        y = 290 + i * 100
        b.append('<line class="flow" x1="405" y1="%d" x2="420" y2="%d" stroke="{muted}" stroke-width="2.5"/>' % (y + 42, y + 42))
        b.append('<rect x="420" y="%d" width="310" height="84" rx="12" fill="{panel}" stroke="{rule}" stroke-width="1.6"/>' % y)
        b.append(text(436, y + 32, srv, 17, 600, "blue", "start", MONO))
        b.append(text(714, y + 32, sub, 15, 400, "muted", "end"))
        b.append('<path d="M440,%d h18" stroke="{muted}" stroke-width="2" marker-end="url(#arr)"/>' % (y + 57))
        b.append(text(470, y + 64, app, 21, 700, "ink", "start"))
    # the printer, under Bambu Studio
    b.append('<line class="flow" x1="575" y1="674" x2="575" y2="712" stroke="{muted}" stroke-width="2.5" marker-end="url(#arr)"/>')
    b.append(text(590, 698, "its own channel", 16, 400, "muted", "start"))
    b.append('<path d="M495,726 a80,12 0 0 1 160,0 v54 a80,12 0 0 1 -160,0 z" fill="{fill}" stroke="{ink}" stroke-width="2"/>')
    b.append('<ellipse cx="575" cy="726" rx="80" ry="12" fill="none" stroke="{ink}" stroke-width="2"/>')
    b.append(text(575, 758, "your printer", 21, 700))
    for i in range(3):  # layers going down as the print arrives
        b.append('<rect x="%d" y="%d" width="%d" height="4" rx="2" fill="{orange}" opacity="0" class="motion">'
                 '<animate attributeName="opacity" dur="%gs" repeatCount="indefinite" values="0;0;1;1;0" keyTimes="0;%.3f;%.3f;0.96;1"/></rect>'
                 % (535 + i * 5, 784 - i * 6, 80 - i * 10, CYCLE, 0.80 + i * 0.03, 0.81 + i * 0.03))

    # Legend
    b.append('<circle cx="70" cy="676" r="7" fill="{orange}"/>')
    b.append(text(86, 683, "a print: you approve each send", 18, 400, "ink", "start"))
    b.append('<circle cx="70" cy="712" r="7" fill="{blue}"/>')
    b.append(text(86, 719, "a build: past the guard to the shell", 18, 400, "ink", "start"))

    # The two travellers
    pts = [(380, 80), (380, 198), (380, 246), (405, 246), (405, 632), (575, 632), (575, 752)]
    f = lengths(pts)
    # 0 -> Claude Code by 0.14, wait for the approval until 0.32, down to Bambu Studio by 0.66, to the printer by 0.80
    kp = "0;%.4f;%.4f;%.4f;%.4f;1;1" % (f[1], f[1], f[5], f[5])
    b.append('<circle r="8" fill="{orange}" class="motion"><animateMotion dur="%gs" repeatCount="indefinite" calcMode="linear" '
             'path="%s" keyPoints="%s" keyTimes="0;0.14;0.32;0.62;0.66;0.80;1"/>'
             '<animate attributeName="opacity" dur="%gs" repeatCount="indefinite" values="0;1;1;0;0" keyTimes="0;0.03;0.80;0.84;1"/></circle>'
             % (CYCLE, path(pts), kp, CYCLE))
    pts = [(205, 246), (205, 330), (205, 500)]
    f = lengths(pts)
    b.append('<circle r="8" fill="{blue}" class="motion"><animateMotion dur="%gs" repeatCount="indefinite" calcMode="linear" '
             'path="%s" keyPoints="0;0;%.4f;%.4f;1;1" keyTimes="0;0.50;0.62;0.74;0.86;1"/>'
             '<animate attributeName="opacity" dur="%gs" repeatCount="indefinite" values="0;0;1;1;0;0" keyTimes="0;0.50;0.52;0.86;0.90;1"/></circle>'
             % (CYCLE, path(pts), f[1], f[1], CYCLE))
    return svg(W, H, "How the plugin fits together",
               "You ask Claude Code, which has the plugin's 18 skills, and approve each send. Its shell commands pass the "
               "print guard, which reads each one, on their way to the shell: FreeCAD builds, Blender renders, Bambu "
               "Studio's command-line slicer and the helper scripts. Four MCP servers drive their apps: freecad drives "
               "FreeCAD, blender drives Blender, cadcraft a headless CADCraft session, and bambu-studio drives Bambu Studio's "
               "own window, which sends a job to your printer over its own channel.", "\n".join(b))


# -- 2. One print -----------------------------------------------------------------------------------------------------

STEPS = [  # (from, to, words, kind): kind "ask" for the person's consents
    ("Claude Code", "bambu-studio", "bambu_status: is the printer free?", ""),
    ("bambu-studio", "Claude Code", "idle. Printing, preparing or paused: stop here", ""),
    ("Claude Code", "bambu-studio", "bambu_slice, then bambu_preview", ""),
    ("bambu-studio", "Bambu Studio", "slice, open the Send dialog and read it", ""),
    ("bambu-studio", "Claude Code", "a token, the dialog's fields, a screenshot", ""),
    ("Claude Code", "You", "printer, plate, time, grams, slots: is the bed clear, and shall I send it?", ""),
    ("You", "Claude Code", "yes, to this print", "ask"),
    ("Claude Code", "You", "Claude Code's own prompt, showing the whole job", ""),
    ("You", "Claude Code", "approve", "ask"),
    ("Claude Code", "bambu-studio", "bambu_send(token, expect)", ""),
    ("bambu-studio", "Bambu Studio", "read the dialog again, match it to expect, click Send once", ""),
    ("bambu-studio", "Claude Code", "started", ""),
    ("Claude Code", "bambu-studio", "bambu_status, bambu_snapshot", ""),
    ("Claude Code", "You", "what the first layers look like", ""),
]
ROW, TOP = 88, 40


def wrap(s, n):
    out, line = [], ""
    for w in s.split():
        if line and len(line) + 1 + len(w) > n:
            out.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    return out + [line]


def chip(x, y, who):
    mono = who == "bambu-studio"
    w = len(who) * (10.8 if mono else 10.2) + 24
    color = "orange" if who == "You" else ("blue" if mono else "ink")
    return w, ('<rect x="%g" y="%g" width="%g" height="30" rx="15" fill="{panel}" stroke="{%s}" stroke-width="1.6"/>%s' % (
        x, y, w, color, text(x + w / 2, y + 21, who, 17, 600, color, "middle", MONO if mono else SANS)))


def print_flow():
    W = 760
    H = TOP + len(STEPS) * ROW + 30
    b = ['<line x1="48" y1="%d" x2="48" y2="%d" stroke="{rule}" stroke-width="2"/>' % (TOP + 20, TOP + (len(STEPS) - 1) * ROW + 20)]
    # the moving highlight, one row at a time
    n = len(STEPS)
    ys = ";".join(str(TOP + i * ROW - 6) for i in range(n)) + ";%d" % (TOP + (n - 1) * ROW - 6)
    kt = ";".join("%.4f" % (i / (n + 1)) for i in range(n)) + ";1"
    dur = 1.1 * (n + 1)
    b.append('<rect x="20" y="%d" width="720" height="%d" rx="14" fill="{glow}" class="motion">'
             '<animate attributeName="y" dur="%gs" repeatCount="indefinite" calcMode="discrete" values="%s" keyTimes="%s"/></rect>'
             % (TOP - 6, ROW - 2, dur, ys, kt))
    for i, (a, z, words, kind) in enumerate(STEPS):
        y = TOP + i * ROW
        ask = kind == "ask"
        b.append('<circle cx="48" cy="%d" r="17" fill="{%s}" stroke="{%s}" stroke-width="2"/>' % (
            y + 20, "warm" if ask else "panel", "orange" if ask else "rule"))
        b.append(text(48, y + 26, str(i + 1), 17, 700, "orange" if ask else "ink"))
        w1, c1 = chip(80, y + 5, a)
        b.append(c1)
        b.append('<path d="M%g,%d h22" stroke="{muted}" stroke-width="2" marker-end="url(#arr)"/>' % (80 + w1 + 8, y + 20))
        _, c2 = chip(80 + w1 + 40, y + 5, z)
        b.append(c2)
        lines = wrap(words, 62)
        for k, line in enumerate(lines[:2]):
            b.append(text(82, y + 56 + k * 22, line, 18, 600 if ask else 400, "orange" if ask else "ink", "start"))
    return svg(W, H, "One print, from the preview to the first layer",
               "Fourteen steps. Claude Code asks bambu-studio whether the printer is free and stops if it is printing, "
               "preparing or paused; slices and previews; bambu-studio opens and reads Bambu Studio's Send dialog and returns a "
               "token, the dialog's fields and a screenshot. Claude Code reads the job back and asks whether the bed is clear "
               "and whether to send; you say yes to this print, Claude Code's own prompt shows the whole job, and you approve. "
               "Then bambu_send with the token and what you agreed to: bambu-studio reads the dialog again, checks it matches, "
               "and clicks Send once. It reports started, and Claude Code watches the first layers.", "\n".join(b))


def render(template, theme):
    out = template
    for k, v in THEMES[theme].items():
        out = out.replace("{%s}" % k, v)
    return out


def files():
    out = {}
    for name, make in (("how", how), ("print", print_flow)):
        t = make()
        for theme in THEMES:
            out["%s-%s.svg" % (name, theme)] = render(t, theme)
    return out


if __name__ == "__main__":
    check = "--check" in sys.argv
    stale = []
    for name, data in files().items():
        p = HERE / name
        if check:
            if not p.exists() or p.read_text(encoding="utf-8") != data:
                stale.append(name)
        else:
            p.write_text(data, encoding="utf-8")
            print("wrote", p.relative_to(HERE.parent.parent.parent))
    if stale:
        sys.exit("stale: %s (run python3 -I docs/assets/readme/diagrams.py)" % ", ".join(stale))
