"""Refresh the recent public repository links in both profile READMEs."""
import argparse
import json
from pathlib import Path
import subprocess
from terminal import generate

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "scripts" / "recent.json"
START = "<!-- recent:start -->"
END = "<!-- recent:end -->"


def fetch():
    pages = json.loads(subprocess.check_output([
        "gh", "api", "--paginate", "--slurp",
        "users/Jet-black999/repos?type=owner&per_page=100",
    ]))
    repositories = [
        repo for page in pages for repo in page
        if not repo["fork"] and not repo["private"]
        and repo["name"].lower() != "jet-black999"
        and repo["pushed_at"]
    ]
    repositories.sort(
        key=lambda repo: (repo["pushed_at"], repo["name"]), reverse=True
    )
    return [
        {key: repo[key] for key in ("name", "html_url", "pushed_at")}
        for repo in repositories[:3]
    ]


def update(paths, records):
    links = " · ".join(
        f"[{repo['name']}]({repo['html_url']})" for repo in records
    )
    changes = []
    for path in paths:
        original = path.read_text(encoding="utf-8")
        if (
            original.count(START) != 1
            or original.count(END) != 1
            or original.index(START) >= original.index(END)
        ):
            raise ValueError(f"Expected one valid recent activity block in {path}")
        left, remainder = original.split(START)
        _, right = remainder.split(END)
        changes.append((path, f"{left}{START}\n{links}\n{END}{right}"))
    for path, content in changes:
        if path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Use the saved snapshot")
    args = parser.parse_args()
    records = (
        json.loads(SNAPSHOT.read_text(encoding="utf-8"))
        if args.offline else fetch()
    )
    sources = [ROOT / "profile.md", ROOT / "profile.en.md"]
    update(sources, records)
    for source in sources:
        generate(source)
    SNAPSHOT.write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
