"""Draw contiguous, individually linked strips from the two Markdown profiles."""
from html import escape
from pathlib import Path
import re
from textwrap import wrap

ASSETS = Path(__file__).resolve().parents[1] / "assets/profile"
OUT = ASSETS / "terminal"
BG, BAR = "#20231E", "#30332C"
AMBER, PAPER, MUTED = "#FFBE70", "#F4F1E8", "#C3C8BA"
RULE = "#44483D"
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


class Screen:
    def __init__(self, mobile):
        self.mobile = mobile
        self.width, self.pad, self.font = (400, 22, 17) if mobile else (800, 36, 19)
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
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{self.y}" viewBox="0 0 {width:g} {self.y}" preserveAspectRatio="none" font-family="ui-monospace, Menlo, Consolas, monospace">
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

    def header(self, block, source, en):
        heading, details, links = block.strip().split("\n\n")
        handle, degree, role = map(str.strip, details.splitlines())
        m, w = self.mobile, self.width
        for i, color in enumerate([AMBER, "#B78A54", "#786344"]):
            self.shapes.append(f'<circle cx="{self.pad+i*17}" cy="23" r="4.5" fill="{color}"/>')
        self.y = 29
        self.text(w/2, handle, 16, PAPER, "middle")
        self.text(w-self.pad, "Text ↗" if en else "Texto ↗", 15, AMBER, "end")
        self.y = 46
        self.finish("bar", source, bg=BAR)

        self.y = 62 if m else 83
        self.text(w/2, heading.removeprefix("# "), 34 if m else 48, AMBER, "middle", True)
        self.y += 34 if m else 42
        self.text(w/2, role, 17 if m else 23, PAPER, "middle")
        self.y += 27 if m else 34
        self.text(w/2, degree, 16 if m else 19, MUTED, "middle")
        self.y += 15
        self.finish("identity")

        for (label, url), key, pct in zip(LINK.findall(links)[:3],
                                          ["linkedin", "repos", "language"], [30, 40, 30], strict=True):
            width = w * pct / 100
            chip = (104 if m else 160) if key != "repos" else width - 8
            x = {"linkedin": width-chip-4, "repos": 4, "language": 4}[key]
            if key == "language":
                url = "README.md" if en else "README.en.md"
            self.shapes.append(
                f'<rect x="{x}" y="6" width="{chip}" height="42" rx="6" fill="{BAR}"/>'
            )
            self.y = 33
            self.text(x+chip/2, label, 16 if m else 18, AMBER, "middle", True)
            self.y = 56
            self.finish(key, url, pct)

    def section(self, title, icon):
        self.y += 26
        self.rule()
        size = 21 if self.mobile else 26
        self.y += 34 if self.mobile else 42
        self.icon(icon, 38 if self.mobile else 44)
        self.y -= round(size*1.1)
        self.lines(title, size, AMBER, 38 if self.mobile else 46, True)
        self.y += 9

    def project(self, block, icon):
        heading, summary, *extra = block.strip().split("\n\n")
        link = LINK.fullmatch(heading)
        name, href = link.groups() if link else (heading, None)
        context, description = summary.splitlines()
        self.y += 29
        self.icon(icon, 34)
        self.y -= 18 if self.mobile else 23
        self.lines(name + (" ↗" if href else ""), 17 if self.mobile else 22, PAPER, 33, True)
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
        self.lines("Markdown ↗", 16, AMBER)
        self.y += 23
        self.finish("footer", source.name, bg=BAR)
        return self.strips


def generate(source):
    """Use adjacent inline images with top alignment to avoid baseline gaps."""
    OUT.mkdir(exist_ok=True)
    lang = "en" if source.name == "profile.en.md" else "pt"
    desktop, mobile = (Screen(m).render(source) for m in (False, True))
    parts = [f'<!-- Generated from {source.name} by scripts/profile.py --offline. Simple Icons (CC0). -->\n\n<p>']
    for normal, small in zip(desktop, mobile, strict=True):
        key, href, pct, alt, svg = normal
        assert normal[:3] == small[:3]
        base = f"{lang}-{key}"
        (OUT / f"{base}.svg").write_text(svg)
        (OUT / f"{base}-mobile.svg").write_text(small[-1])
        path = f"assets/profile/terminal/{base}"
        image = (f'<picture><source\n media="(max-width: 879px)" srcset="{path}-mobile.svg">'
                 f'<img align="top" width="{pct}%" src="{path}.svg" alt="{escape(alt)}"></picture>')
        parts.append(f'<a href="{escape(href)}">{image}</a>' if href else image)
    parts.append("</p>\n")
    source.with_name(source.name.replace("profile", "README")).write_text("".join(parts))
