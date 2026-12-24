"""Draw contiguous, individually linked strips from the two Markdown profiles."""
from html import escape
from pathlib import Path
import re
from textwrap import wrap

ASSETS = Path(__file__).resolve().parents[1] / "assets/profile"
OUT = ASSETS / "terminal"
BG, BAR = "#20231E", "#191C18"
AMBER, PAPER, MUTED = "#FFBE70", "#F4F1E8", "#C3C8BA"
RULE = "#44483D"
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


class Screen:
    def __init__(self, width):
        self.width = width
        self.mobile = width == 400
        self.pad = {400: 22, 560: 28, 800: 36}[width]
        self.font = 16
        self.y = 0
        self.shapes = []
        self.alt = []
        self.strips = []

    def text(self, x, value, size, color=PAPER, anchor="start", bold=False):
        weight = ' font-weight="bold"' if bold else ''
        self.shapes.append(
            f'<text x="{x}" y="{self.y}" font-size="{size}" fill="{color}"'
            f' text-anchor="{anchor}"{weight}>{escape(value)}</text>'
        )
        self.alt.append(value)

    def lines(self, value, size, color=PAPER, indent=0, bold=False):
        cols = int((self.width - self.pad * 2 - indent) / (size * 0.615))
        for line in wrap(value, cols, break_on_hyphens=False):
            self.y += round(1.46 * size)
            self.text(self.pad + indent, line, size, color, bold=bold)

    def finish(self, key, href=None, pct=100, bg=BG):
        width = self.width * pct / 100
        alt = " ".join(self.alt)
        body = "\n".join(self.shapes)
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{self.y}" viewBox="0 0 {width:g} {self.y}" preserveAspectRatio="none" font-family="IBM Plex Mono, JetBrains Mono, Source Code Pro, ui-monospace, Menlo, Consolas, monospace">
<title>{escape(alt)}</title>
<rect width="100%" height="100%" fill="{bg}"/>
{body}
</svg>
"""
        self.strips.append((key, href, pct, alt, svg))
        self.shapes, self.alt, self.y = [], [], 0

    def rule(self):
        self.shapes.append(
            f'<path d="M{self.pad} {self.y}.5H{self.width-self.pad}" stroke="{RULE}"/>'
        )

    def icon(self, name, size=30):
        path = (ASSETS / f"icon-{name}.svg").read_text().splitlines()[2].strip()
        self.shapes.append(
            f'<g transform="translate({self.pad-4} {self.y-size*.5}) scale({size/40})">{path}</g>'
        )

    def topbar(self, handle, source, en):
        # EP monogram and two printed-circuit traces between the two labels.
        x = self.pad
        self.shapes.append(
            f'<path transform="translate({x} 14)" fill="{AMBER}" d="M0 0H14L11 3H3V13H14L11 16H0Z'
            ' M5 6.5H13L10 9.5H5Z M16 0H27L30 3V8L27 11H21V8H26L27 7V4L26 3H19V16H16Z"/>'
        )
        self.y = 27
        self.text(x+42, handle, 14, PAPER)
        label = "Text version ↗" if en else "Versão em texto ↗"
        if self.mobile:
            label = "Text ↗" if en else "Texto ↗"
        self.text(self.width-x, label, 14, AMBER, "end")
        left = x + 171
        right = self.width - x - len(label)*9 - 18
        bend = left + round((right-left)*0.65)
        if right - left >= 60:
            self.shapes.append(
                f'<g stroke="#8F7651" fill="none"><path d="M{left} 19.5H{bend-12}l6 6H{right-3}'
                f' M{left+3} 25.5H{bend-24}m22-6H{right}"/>'
                f'<circle cx="{left}" cy="25.5" r="2.5"/><circle cx="{right}" cy="25.5" r="2.5"/></g>'
            )
        self.y = 43
        self.shapes.append(f'<path d="M0 42.5H{self.width}" stroke="{RULE}"/>')
        self.finish("bar", source, bg=BAR)

    def header(self, block, source, en):
        heading, details, links = block.strip().split("\n\n")
        handle, degree, role = map(str.strip, details.splitlines())
        m, w = self.mobile, self.width
        self.topbar(handle, source, en)
        self.y = 49 if m else 64
        self.text(w/2, heading.removeprefix("# "), {400: 28, 560: 32, 800: 36}[w], AMBER, "middle", True)
        self.y += 30 if m else 34
        self.text(w/2, role, 16 if m else 18, PAPER, "middle")
        self.y += 24 if m else 27
        self.text(w/2, degree, 15 if m else 16, MUTED, "middle")
        self.y += 13
        self.finish("identity")

        for (label, url), key, pct in zip(LINK.findall(links)[:3],
                                          ["linkedin", "repos", "language"], [35, 30, 35], strict=True):
            width = w * pct / 100
            if key == "language":
                url = "README.md" if en else "README.en.md"
            if key == "repos":
                self.shapes.append(f'<path d="M0.5 12V32M{width-0.5} 12V32" stroke="#55594D"/>')
            self.y = 27
            offset = 62 if m else 85
            center = {"linkedin": width-offset, "repos": width/2, "language": offset}[key]
            self.text(center, label, 14 if m else 15, AMBER, "middle", True)
            self.y = 44
            self.finish(key, url, pct)

    def section(self, title, icon):
        self.y += 19
        self.rule()
        size = 19 if self.mobile else 21
        self.y += 30 if self.mobile else 34
        self.icon(icon, 34 if self.mobile else 36)
        self.y -= round(size*1.1)
        self.lines(title, size, AMBER, 34 if self.mobile else 37, True)
        self.y += 9

    def project(self, block, icon):
        heading, summary, *extra = block.strip().split("\n\n")
        link = LINK.fullmatch(heading)
        name, href = link.groups() if link else (heading, None)
        context, description = summary.splitlines()
        self.y += 23
        self.icon(icon, 30)
        self.y -= 17 if self.mobile else 19
        self.lines(name + (" ↗" if href else ""), 16 if self.mobile else 18, PAPER, 29, True)
        self.y += 2
        self.lines(context.strip("* "), self.font-1, AMBER)
        self.y += 5
        self.lines(description, self.font)
        if extra:
            self.y += 5
            self.lines(extra[0].strip("`"), self.font-1, MUTED)
        self.y += 5 if len(extra) == 2 else 19
        self.finish({"network": "ftp", "ai": "gpu", "code": "pipesurf", "skills": "monitor", "team": "domains"}[icon], href)
        if len(extra) == 2:
            label, demo = LINK.fullmatch(extra[1]).groups()
            self.lines(label, self.font-1, AMBER)
            self.y += 19
            self.finish("demo", demo)

    def render(self, source):
        intro, about, projects, skills, experience = source.read_text().split("\n## ")
        self.header(intro, source.name, source.name == "profile.en.md")
        title, body = about.strip().split("\n\n")
        self.section(title, "about")
        self.lines(body, self.font)
        title, *items = projects.strip().split("\n### ")
        self.section(title.strip(), "projects")
        self.finish("about")
        for item, icon in zip(items, ["ai", "code", "skills", "network"], strict=True):
            self.project(item, icon)

        title, *groups = skills.strip().split("\n\n")
        self.section(title, "skills")
        logos = (ASSETS / "core-stack.svg").read_text().splitlines()
        scale = (self.width - 2*self.pad)/640
        self.y += 10
        self.shapes.append(f'<g transform="translate({self.pad} {self.y}) scale({scale})">')
        self.shapes.extend(logos[3:-1])
        self.shapes.append("</g>")
        self.y += round(56 * scale)
        for group in groups:
            label, description = group.splitlines()
            self.y += 13
            self.lines(label.strip("* "), self.font+1, AMBER, bold=True)
            self.lines(description, self.font)

        history, raymax, recent = experience.split("\n### ")
        title, body = history.strip().split("\n\n")
        self.section(title, "experience")
        self.lines(body, self.font)
        self.y += 12
        self.project(raymax, "team")
        self.section(recent.splitlines()[0], "recent")
        self.y += 7
        self.finish("activity")
        for i, (name, url) in enumerate(LINK.findall(recent)):
            self.lines(name + " ↗", self.font)
            self.y += 15
            self.finish(f"recent-{i+1}", url)
        self.y += 15
        self.lines("Markdown ↗", 14, AMBER)
        self.y += 18
        self.finish("footer", source.name, bg=BAR)
        return self.strips


def generate(source):
    """Use adjacent inline images with top alignment to avoid baseline gaps."""
    OUT.mkdir(exist_ok=True)
    lang = "en" if source.name == "profile.en.md" else "pt"
    desktop, tablet, mobile = (Screen(width).render(source) for width in (800, 560, 400))
    parts = [f'<!-- Generated from {source.name} by scripts/profile.py --offline. Simple Icons (CC0). -->\n\n<p>']
    for normal, medium, small in zip(desktop, tablet, mobile, strict=True):
        key, href, pct, alt, svg = normal
        assert normal[:3] == medium[:3] == small[:3]
        base = f"{lang}-{key}"
        (OUT / f"{base}.svg").write_text(svg)
        (OUT / f"{base}-tablet.svg").write_text(medium[-1])
        (OUT / f"{base}-mobile.svg").write_text(small[-1])
        path = f"assets/profile/terminal/{base}"
        image = (f'<picture><source\n media="(max-width: 525px)" srcset="{path}-mobile.svg">'
                 f'<source media="(max-width: 1019px)" srcset="{path}-tablet.svg">'
                 f'<img align="top" width="{pct}%" src="{path}.svg" alt="{escape(alt)}"></picture>')
        parts.append(f'<a href="{escape(href)}">{image}</a>' if href else image)
    parts.append("</p>\n")
    source.with_name(source.name.replace("profile", "README")).write_text("".join(parts))
