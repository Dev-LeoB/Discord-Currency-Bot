import re


URL = re.compile(r"(?i)(?:[a-z][a-z0-9+.-]{0,31}://|www\.)[^\s<>]+")
DISCORD_TAG = re.compile(r"<(?:@|#|:|a:|t:)[^>\n]+>")


def message_fragments(message):
    """Read visible text only. Never resolve links or fetch remote resources."""
    seen = set()
    remaining = 10000

    def visible_parts():
        yield message.content
        for embed in message.embeds[:10]:
            yield embed.title
            yield embed.description
            for field in embed.fields[:25]:
                yield field.name
                yield field.value

    for part in visible_parts():
        if not remaining:
            break
        if not part:
            continue
        part = part[:remaining]
        remaining -= len(part)
        clean = URL.sub(" ", DISCORD_TAG.sub(" ", part)).strip()
        if clean and clean not in seen:
            seen.add(clean)
            yield clean
