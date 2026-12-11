
import sys
from pathlib import Path

from validator import validate_html


def main():

    if len(sys.argv) != 2:
        print("Usage: python main.py <html_file>")
        sys.exit(1)

    file_path = Path(sys.argv[1])

    try:
        source = file_path.read_text(encoding="utf-8")

    except (OSError, UnicodeError) as error:
        print(f"Error: Cannot open or read file: {error}")
        sys.exit(1)

    is_valid, message = validate_html(source)

    if is_valid:
        print(message)
    else:
        print("Invalid HTML")
        print(message)
        sys.exit(1)


if __name__ == "__main__":
    main() 