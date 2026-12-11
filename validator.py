
from stack import Stack
from tokenizer import tokenize, HTMLSyntaxError


# HTML elements that do not require closing tags
VOID_ELEMENTS = {
    "br",
    "hr",
    "img",
    "meta",
    "link",
    "input"
}


def validate_html(source):
    """
    Validate an HTML document using a Stack.

    Returns:
        (True, "Valid HTML") if the document is valid.
        (False, error_message) if the document is invalid.
    """

    # ------------------------------------------------
    # SECTION 1: TOKENIZE THE HTML SOURCE
    # ------------------------------------------------

    try:
        tokens = tokenize(source)

    except HTMLSyntaxError as error:
        return False, (
            f"Line {error.line}: {error.message}."
        )

    # ------------------------------------------------
    # SECTION 2: INITIALIZE THE STACK AND TRACKERS
    # ------------------------------------------------

    stack = Stack()

    doctype_seen = False
    root_seen = False
    root_closed = False

    head_seen = False
    head_closed = False

    body_seen = False
    body_closed = False

    # ------------------------------------------------
    # SECTION 3: PROCESS EVERY TOKEN
    # ------------------------------------------------

    for token in tokens:

        kind = token["kind"]
        name = token["name"]
        line = token["line"]

        # --------------------------------------------
        # 3A. HTML COMMENTS
        # --------------------------------------------

        if kind == "comment":
            continue

        # --------------------------------------------
        # 3B. DOCTYPE
        # --------------------------------------------

        if kind == "doctype":

            if doctype_seen:
                return False, (
                    f"Line {line}: Duplicate doctype."
                )

            if root_seen:
                return False, (
                    f"Line {line}: Doctype must appear before <html>."
                )

            doctype_seen = True
            continue

        # --------------------------------------------
        # 3C. TEXT CONTENT
        # --------------------------------------------

        if kind == "text":

            # Text outside the root must be whitespace.
            if stack.is_empty():

                if name.strip():
                    return False, (
                        f"Line {line}: Text outside <html>."
                    )

            else:

                parent = stack.peek()[0]

                # Direct text inside html is not allowed.
                if parent == "html" and name.strip():
                    return False, (
                        f"Line {line}: Text directly inside <html> "
                        "is not allowed."
                    )

                # Direct text inside head is not allowed.
                # Text inside elements within head is allowed.
                if parent == "head" and name.strip():
                    return False, (
                        f"Line {line}: Text directly inside <head> "
                        "is not allowed."
                    )

            continue

        # --------------------------------------------
        # 3D. OPENING TAGS
        # --------------------------------------------

        if kind == "open":

            # Nothing can be opened after </html>.
            if root_closed:
                return False, (
                    f"Line {line}: Element found after </html>."
                )

            # Handle the HTML root.
            if name == "html":

                if root_seen:
                    return False, (
                        f"Line {line}: Multiple <html> roots."
                    )

                if not doctype_seen:
                    return False, (
                        f"Line {line}: Expected <!DOCTYPE html> "
                        "before <html>."
                    )

                if not stack.is_empty():
                    return False, (
                        f"Line {line}: <html> cannot be nested."
                    )

                if token["self_closing"]:
                    return False, (
                        f"Line {line}: <html> requires a closing tag."
                    )

                root_seen = True
                stack.push(("html", line))
                continue

            # All other elements must be inside html.
            if stack.is_empty():
                return False, (
                    f"Line {line}: <{name}> is outside <html>."
                )

            # ----------------------------------------
            # Handle structural elements: head and body
            # ----------------------------------------

            if name in {"head", "body"}:

                parent = stack.peek()[0]

                # head and body must be direct children of html.
                if parent != "html":
                    return False, (
                        f"Line {line}: <{name}> must be directly "
                        "inside <html>."
                    )

                if token["self_closing"]:
                    return False, (
                        f"Line {line}: <{name}> requires a closing tag."
                    )

                if name == "head":

                    if head_seen:
                        return False, (
                            f"Line {line}: Duplicate <head>."
                        )

                    if body_seen:
                        return False, (
                            f"Line {line}: <head> must precede <body>."
                        )

                    head_seen = True

                if name == "body":

                    if not head_seen or not head_closed:
                        return False, (
                            f"Line {line}: Expected </head> "
                            "before <body>."
                        )

                    if body_seen:
                        return False, (
                            f"Line {line}: Duplicate <body>."
                        )

                    body_seen = True

                stack.push((name, line))
                continue

            # ----------------------------------------
            # Handle ordinary HTML elements
            # ----------------------------------------

            # An ordinary element must be somewhere
            # inside head or body.
            inside_head_or_body = any(
                tag in {"head", "body"}
                for tag, opening_line in stack.items
            )

            if not inside_head_or_body:
                return False, (
                    f"Line {line}: <{name}> is in an invalid position."
                )

            # Void elements do not need to be pushed.
            if name in VOID_ELEMENTS:
                continue

            # Ordinary elements must have explicit
            # closing tags, so reject self-closing syntax.
            if token["self_closing"]:
                return False, (
                    f"Line {line}: <{name}> requires an explicit "
                    "closing tag."
                )

            # Store the tag name and opening line.
            stack.push((name, line))
            continue

        # --------------------------------------------
        # 3E. CLOSING TAGS
        # --------------------------------------------

        if kind == "close":

            # Void elements must never have closing tags.
            if name in VOID_ELEMENTS:
                return False, (
                    f"Line {line}: Void element <{name}> "
                    "must not have a closing tag."
                )

            # A closing tag without an opening tag is invalid.
            if stack.is_empty():
                return False, (
                    f"Line {line}: Unexpected </{name}>."
                )

            # Check the most recently opened tag.
            expected_name, opening_line = stack.peek()

            # Closing tags must follow LIFO order.
            if name != expected_name:
                return False, (
                    f"Line {line}: Expected </{expected_name}>, "
                    f"found </{name}>."
                )

            # Remove the matching opening tag.
            stack.pop()

            # Update structural trackers.
            if name == "head":
                head_closed = True

            elif name == "body":
                body_closed = True

            elif name == "html":

                if not head_seen or not head_closed:
                    return False, (
                        f"Line {line}: Missing or unclosed <head>."
                    )

                if not body_seen or not body_closed:
                    return False, (
                        f"Line {line}: Missing or unclosed <body>."
                    )

                root_closed = True

            continue

    # ------------------------------------------------
    # SECTION 4: CHECK THE END OF THE FILE
    # ------------------------------------------------

    # Check for unclosed tags first.
    if not stack.is_empty():

        tag_name, opening_line = stack.peek()

        return False, (
            f"Line {opening_line}: Unclosed <{tag_name}>."
        )

    # Check required document structure.
    if not doctype_seen:
        return False, "Line 1: Missing <!DOCTYPE html>."

    if not root_seen:
        return False, "Line 1: Missing <html> root."

    if not head_seen:
        return False, "Line 1: Missing <head>."

    if not head_closed:
        return False, "Line 1: Unclosed <head>."

    if not body_seen:
        return False, "Line 1: Missing <body>."

    if not body_closed:
        return False, "Line 1: Unclosed <body>."

    if not root_closed:
        return False, "Line 1: Unclosed <html>."

    # ------------------------------------------------
    # SECTION 5: DOCUMENT IS VALID
    # ------------------------------------------------

    return True, "Valid HTML" 