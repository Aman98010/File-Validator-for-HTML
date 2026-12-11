
import re


class HTMLSyntaxError(Exception):
    def __init__(self, message, line):
        self.message = message
        self.line = line
        super().__init__(message)


def parse_opening_tag(content, line):
    """Extract a tag name, attributes and self-closing status."""

    match = re.match(r"^([A-Za-z][A-Za-z0-9:-]*)", content)

    if not match:
        raise HTMLSyntaxError("Malformed opening tag", line)

    name = match.group(1)
    rest = content[match.end():]

    self_closing = False

    if rest.rstrip().endswith("/"):
        self_closing = True
        rest = rest.rstrip()[:-1]

    # Validate attributes without being confused by quoted values.
    i = 0

    while i < len(rest):
        if rest[i].isspace():
            i += 1
            continue

        attr = re.match(r"[A-Za-z_:][A-Za-z0-9_.:-]*", rest[i:])

        if not attr:
            raise HTMLSyntaxError("Malformed attribute", line)

        i += len(attr.group())

        while i < len(rest) and rest[i].isspace():
            i += 1

        if i < len(rest) and rest[i] == "=":
            i += 1

            while i < len(rest) and rest[i].isspace():
                i += 1

            if i >= len(rest):
                raise HTMLSyntaxError("Unfinished attribute value", line)

            if rest[i] in ("'", '"'):
                quote = rest[i]
                i += 1
                end = rest.find(quote, i)

                if end == -1:
                    raise HTMLSyntaxError("Unclosed attribute quotation", line)

                i = end + 1

            else:
                start = i

                while i < len(rest) and not rest[i].isspace():
                    if rest[i] in "<>'\"=`":
                        raise HTMLSyntaxError("Malformed attribute value", line)
                    i += 1

                if i == start:
                    raise HTMLSyntaxError("Missing attribute value", line)

    return name, self_closing


def tokenize(source):
    """Convert HTML source into tokens with line numbers."""

    tokens = []
    i = 0
    line = 1
    length = len(source)

    def add_token(kind, name=None, self_closing=False):
        tokens.append({
            "kind": kind,
            "name": name,
            "line": line,
            "self_closing": self_closing
        })

    def advance(end):
        nonlocal i, line
        line += source[i:end].count("\n")
        i = end

    while i < length:

        # Ordinary text
        if source[i] != "<":
            end = source.find("<", i)

            if end == -1:
                end = length

            add_token("text", source[i:end])
            advance(end)
            continue

        # HTML comments
        if source.startswith("<!--", i):
            end = source.find("-->", i + 4)

            if end == -1:
                raise HTMLSyntaxError("Unfinished HTML comment", line)

            end += 3
            add_token("comment")
            advance(end)
            continue

        # Doctype
        if source[i:i + 9].lower() == "<!doctype":
            end = source.find(">", i + 2)

            if end == -1:
                raise HTMLSyntaxError("Unfinished doctype", line)

            content = source[i:end + 1]

            if not re.fullmatch(r"<!DOCTYPE\s+html\s*>",
                                content, re.IGNORECASE):
                raise HTMLSyntaxError("Malformed doctype", line)

            add_token("doctype")
            advance(end + 1)
            continue

        # Closing tag
        if source.startswith("</", i):
            end = source.find(">", i + 2)

            if end == -1:
                raise HTMLSyntaxError("Unfinished closing tag", line)

            content = source[i + 2:end].strip()

            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9:-]*", content):
                raise HTMLSyntaxError("Malformed closing tag", line)

            add_token("close", content.lower())
            advance(end + 1)
            continue

        # Unsupported declarations or processing instructions
        if source.startswith("<!", i) or source.startswith("<?", i):
            raise HTMLSyntaxError("Unsupported or malformed markup", line)

        # Opening tag: find > while respecting quotation marks
        if i + 1 < length and source[i + 1].isalpha():

            start = i + 1
            j = start
            quote = None

            while j < length:
                char = source[j]

                if quote:
                    if char == quote:
                        quote = None
                elif char in ("'", '"'):
                    quote = char
                elif char == ">":
                    break

                j += 1

            if j >= length:
                raise HTMLSyntaxError("Unfinished opening tag", line)

            content = source[start:j]

            name, self_closing = parse_opening_tag(content, line)

            add_token("open", name.lower(), self_closing)
            advance(j + 1)
            continue

        # A stray < that does not begin valid markup
        raise HTMLSyntaxError("Malformed HTML markup", line)

    return tokens
 