"""User text is stored as Markdown and rendered here to HTML that is safe to show.

Raw HTML in the Markdown is escaped, then the output is cleaned against an allowlist with nh3,
so even a bug in the renderer can't let scripts or styles through.
"""

import nh3
from markdown_it import MarkdownIt

_md = MarkdownIt("commonmark", {"html": False, "linkify": False, "breaks": True}).disable("image")

_TAGS = {
    "p", "br", "strong", "em", "code", "pre", "blockquote", "ul", "ol", "li", "a", "hr",
    "h1", "h2", "h3", "h4", "h5", "h6",
}  # fmt: skip


def render(markdown: str) -> str:
    return nh3.clean(
        _md.render(markdown),
        tags=_TAGS,
        attributes={"a": {"href"}, "ol": {"start"}},
        url_schemes={"http", "https", "mailto"},
        link_rel="noopener noreferrer nofollow ugc",
    )
