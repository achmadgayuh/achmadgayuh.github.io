#!/usr/bin/env python3
"""Zero-dependency static site generator for achmadgayuh.github.io."""

from __future__ import annotations

import html
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
TEMPLATE_DIR = ROOT / "templates"


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def inline_md(text: str) -> str:
    """Escape HTML and convert **bold** and `code` inline markers."""
    s = esc(text)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def sort_by_length(items: list[str]) -> list[str]:
    """Sort tags/pills from longest to shortest for a clean reverse-staircase wrap."""
    return sorted(items, key=len, reverse=True)


def render_nav(nav_items: list[dict], active_href: str) -> str:
    links = []
    for item in nav_items:
        href = item["href"]
        label = esc(item["label"])
        current = ' aria-current="page"' if href == active_href else ""
        links.append(f'        <a href="{esc(href)}"{current}>{label}</a>')
    return "\n".join(links)


def render_terminal(lines: list[dict]) -> str:
    rendered = []
    for line in lines:
        kind = line.get("type", "cmd")
        text = esc(line["text"])
        if kind == "cmd":
            rendered.append(f'<span class="prompt">$</span> {text}')
        else:
            rendered.append(f'<span class="output">{text}</span>')
    return "\n".join(rendered)



def render_work(work: dict) -> str:
    cards = []
    for offer in work.get("offer", []):
        cards.append(
            f'      <article class="card">\n'
            f'        <h3 class="card-title">\n'
            f'          <span>{esc(offer["name"])}</span>\n'
            f'          <span class="badge">{esc(offer["badge"])}</span>\n'
            f'        </h3>\n'
            f'        <p class="card-text">{inline_md(offer["summary"])}</p>\n'
            f'      </article>'
        )
    return "\n\n".join(cards)


def render_projects(projects: list[dict]) -> str:
    cards = []
    for proj in projects:
        sorted_tags = sort_by_length(proj.get("tags", []))
        tags = "\n".join(f"          <li>{esc(t)}</li>" for t in sorted_tags)
        links = "\n".join(
            f'          <a href="{esc(l["url"])}" target="_blank" rel="noopener noreferrer">{esc(l["label"])}</a>'
            for l in proj.get("links", [])
        )
        terminal_block = ""
        if proj.get("terminal"):
            aria = esc(proj.get("terminal_label", f'{proj["name"]} usage example'))
            code = render_terminal(proj["terminal"])
            terminal_block = (
                f'\n        <div class="terminal" role="region" tabindex="0" aria-label="{aria}">\n'
                f"          <pre><code>{code}</code></pre>\n"
                f"        </div>\n"
            )

        cards.append(
            f'      <article class="card">\n'
            f'        <h3 class="card-title">\n'
            f'          <span>{esc(proj["name"])}</span>\n'
            f'          <span class="badge">{esc(proj["version"])}</span>\n'
            f"        </h3>\n"
            f'        <p class="card-text">\n'
            f'          {inline_md(proj["description"])}\n'
            f"        </p>"
            f"{terminal_block}"
            f'        <ul class="tags" aria-label="Technologies and license">\n'
            f"{tags}\n"
            f"        </ul>\n\n"
            f'        <div class="card-links">\n'
            f"{links}\n"
            f"        </div>\n"
            f"      </article>"
        )
    return "\n\n".join(cards)


def render_now_sections(sections: list[dict]) -> str:
    cards = []
    for sec in sections:
        items = "\n".join(
            f"          <li>{inline_md(item)}</li>" for item in sec.get("items", [])
        )
        badge = (
            f'          <span class="badge">{esc(sec["badge"])}</span>\n'
            if sec.get("badge")
            else ""
        )
        cards.append(
            f'      <article class="card">\n'
            f'        <h3 class="card-title">\n'
            f'          <span>{esc(sec["title"])}</span>\n'
            f"{badge}"
            f"        </h3>\n"
            f'        <p class="card-text">{inline_md(sec["summary"])}</p>\n'
            f'        <ul class="now-list">\n'
            f"{items}\n"
            f"        </ul>\n"
            f"      </article>"
        )
    return "\n\n".join(cards)


def render_about(about: dict) -> tuple[str, str]:
    paragraphs = "\n".join(
        f"          <p>\n            {inline_md(p)}\n          </p>"
        for p in about.get("paragraphs", [])
    )
    facts = []
    for group in about.get("facts", []):
        items = "\n".join(
            f"                <li>{esc(item)}</li>" for item in group.get("items", [])
        )
        facts.append(
            f"          <div>\n"
            f'            <dt>{esc(group["label"])}</dt>\n'
            f"            <dd>\n"
            f"              <ul>\n"
            f"{items}\n"
            f"              </ul>\n"
            f"            </dd>\n"
            f"          </div>"
        )
    return paragraphs, "\n".join(facts)

def render_contact(contact: dict) -> str:
    items = []
    for link in contact.get("links", []):
        url = link["url"]
        label = esc(link["label"])
        attrs = (
            ""
            if url.startswith("mailto:")
            else ' target="_blank" rel="noopener noreferrer"'
        )
        items.append(f'        <li><a href="{esc(url)}"{attrs}>{label}</a></li>')
    return "\n".join(items)


def apply_vars(template: str, mapping: dict[str, str]) -> str:
    out = template
    for key, val in mapping.items():
        out = out.replace(f"{{{{{key}}}}}", val)
    leftover = re.findall(r"\{\{[A-Z0-9_]+\}\}", out)
    if leftover:
        raise ValueError(f"Unreplaced template variables: {', '.join(set(leftover))}")
    return out


def load_toml(filename: str) -> dict:
    return tomllib.loads((CONTENT_DIR / filename).read_text(encoding="utf-8"))


def load_tpl(filename: str) -> str:
    return (TEMPLATE_DIR / filename).read_text(encoding="utf-8")


def build() -> None:
    site = load_toml("site.toml")
    projects_data = load_toml("projects.toml")
    now_data = load_toml("now.toml")

    base_tpl = load_tpl("base.html")
    index_tpl = load_tpl("index.html")
    now_tpl = load_tpl("now.html")
    notfound_tpl = load_tpl("404.html")

    about_paragraphs, about_facts = render_about(site["about"])
    contact_links = render_contact(site["contact"])

    aegis = site["aegis"]
    aegis_paragraphs = "\n".join(
        f'        <p class="card-text">\n          {inline_md(para)}\n        </p>'
        for para in aegis.get("paragraphs", [])
    )
    aegis_traits = "\n".join(
        f"          <li>{esc(t)}</li>" for t in sort_by_length(aegis.get("traits", []))
    )

    shared_meta = {
        "BRAND_HREF": "/",
        "CONTACT_TEXT": esc(site["contact"]["text"]),
        "CONTACT_LINKS": contact_links,
        "COPYRIGHT": esc(site["meta"]["copyright"]),
    }

    # 1. Build index.html
    now_highlights = "\n".join(
        f"          <li>{inline_md(item)}</li>" for item in now_data.get("highlights", [])
    )
    index_main = apply_vars(
        index_tpl,
        {
            "STATUS_TEXT": esc(site["hero"]["status"]),
            "HERO_TITLE": esc(site["hero"]["title"]),
            "HERO_TAGLINE": esc(site["hero"]["tagline"]),
            "EMAIL": esc(site["contact"]["email"]),
            "NOW_UPDATED": esc(now_data["updated"]),
            "NOW_HIGHLIGHTS": now_highlights,
            "AEGIS_NAME": esc(aegis["name"]),
            "AEGIS_BADGE": esc(aegis["badge"]),
            "AEGIS_LEAD": inline_md(aegis["lead"]),
            "AEGIS_PARAGRAPHS": aegis_paragraphs,
            "AEGIS_TRAITS": aegis_traits,
            "PROJECTS_HTML": render_projects(projects_data["project"]),
            "ABOUT_PARAGRAPHS": about_paragraphs,
            "ABOUT_FACTS": about_facts,
            "WORK_TITLE": esc(site["work"]["title"]),
            "WORK_INTRO": inline_md(site["work"]["intro"]),
            "WORK_HTML": render_work(site["work"]),
        },
    )
    index_html = apply_vars(
        base_tpl,
        {
            **shared_meta,
            "PAGE_TITLE": esc(site["meta"]["title"]),
            "META_DESCRIPTION": esc(site["meta"]["description"]),
            "CANONICAL_URL": esc(site["meta"]["url"]),
            "BRAND_LABEL": esc(f'{site["hero"]["title"]} — Back to top'),
            "NAV_LINKS": render_nav(site["nav"]["home"], ""),
            "MAIN_CONTENT": index_main,
        },
    )
    (ROOT / "index.html").write_text(index_html, encoding="utf-8")

    # 2. Build now.html
    now_main = apply_vars(
        now_tpl,
        {
            "NOW_INTRO": inline_md(now_data["intro"]),
            "NOW_UPDATED": esc(now_data["updated"]),
            "NOW_LOCATION": esc(now_data["location"]),
            "NOW_SECTIONS": render_now_sections(now_data["section"]),
        },
    )
    now_html = apply_vars(
        base_tpl,
        {
            **shared_meta,
            "PAGE_TITLE": esc(f'Now | {site["hero"]["title"]}'),
            "META_DESCRIPTION": esc(now_data["description"]),
            "CANONICAL_URL": esc(f'{site["meta"]["url"].rstrip("/")}/now'),
            "BRAND_LABEL": esc(f'{site["hero"]["title"]} — Home'),
            "NAV_LINKS": render_nav(site["nav"]["subpage"], "/now"),
            "MAIN_CONTENT": now_main,
        },
    )
    now_dir = ROOT / "now"
    now_dir.mkdir(exist_ok=True)
    (now_dir / "index.html").write_text(now_html, encoding="utf-8")
    if (ROOT / "now.html").exists():
        (ROOT / "now.html").unlink()

    # 3. Build 404.html
    notfound_html = apply_vars(
        base_tpl,
        {
            **shared_meta,
            "PAGE_TITLE": esc(f'Page not found | {site["hero"]["title"]}'),
            "META_DESCRIPTION": esc("Page not found."),
            "CANONICAL_URL": esc(site["meta"]["url"]),
            "BRAND_LABEL": esc(f'{site["hero"]["title"]} — Home'),
            "NAV_LINKS": render_nav(site["nav"]["subpage"], ""),
            "MAIN_CONTENT": notfound_tpl,
        },
    )
    (ROOT / "404.html").write_text(notfound_html, encoding="utf-8")

    print("Built: index.html, now/index.html, 404.html")


if __name__ == "__main__":
    build()
