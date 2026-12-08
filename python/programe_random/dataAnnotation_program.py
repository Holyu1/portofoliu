import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlparse
from urllib.request import Request, urlopen


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.depth = 0
        self.table = None
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            if self.depth == 0:
                self.table = []
            self.depth += 1
        elif tag == "tr" and self.depth == 1:
            if self.row is not None and self.table is not None:
                self.table.append(self.row)
            self.row = []
        elif tag in ("td", "th") and self.depth == 1:
            if self.cell is not None and self.row is not None:
                self.row.append("".join(self.cell).strip())
            self.cell = []

    def handle_data(self, data):
        if self.depth == 1 and self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.depth == 1:
            if self.cell is not None and self.row is not None:
                self.row.append("".join(self.cell).strip())
                self.cell = None
        elif tag == "tr" and self.depth == 1:
            if self.row is not None and self.table is not None:
                self.table.append(self.row)
                self.row = None
        elif tag == "table":
            if self.depth == 1:
                if self.table is not None:
                    self.tables.append(self.table)
                    self.table = None
            if self.depth > 0:
                self.depth -= 1

    def finish(self):
        if self.depth == 1:
            if self.cell is not None and self.row is not None:
                self.row.append("".join(self.cell).strip())
                self.cell = None
            if self.row is not None and self.table is not None:
                self.table.append(self.row)
                self.row = None
            if self.table is not None:
                self.tables.append(self.table)
                self.table = None
                self.depth = 0


def normalize_header(value):
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def get_export_url(url):
    url = url.strip().strip("\"'").strip()

    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
    except ValueError:
        raise ValueError("Not a valid Google Docs URL")

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Not a valid Google Docs URL")

    if hostname not in ("docs.google.com", "www.docs.google.com"):
        raise ValueError("Not a valid Google Docs URL")

    published = re.match(r"^/document/d/e/([^/?]+)", parsed.path)
    if published:
        return f"https://docs.google.com/document/d/e/{published.group(1)}/pub"

    document = re.match(r"^/document/d/([^/?]+)", parsed.path)
    if document:
        return f"https://docs.google.com/document/d/{document.group(1)}/export?format=html"

    raise ValueError("Not a valid Google Docs URL")


def parse_points_from_html(html: str) -> list[tuple[int, str, int]]:
    parser = TableParser()
    parser.feed(html)
    parser.finish()

    for rows in parser.tables:
        if not rows:
            continue

        headers = [normalize_header(value) for value in rows[0]]

        x_col = next((i for i, h in enumerate(headers) if h in ("x", "x coord", "x coordinate") ), None)
        char_col = next((i for i, h in enumerate(headers) if h in ("char", "character", "unicode character")), None)
        y_col = next((i for i, h in enumerate(headers) if h in ("y", "y coord", "y coordinate")), None)

        if x_col is None or char_col is None or y_col is None:
            continue

        pts = []
        largest_col = max(x_col, char_col, y_col)
        for i, row in enumerate(rows[1:], start=2):
            if len(row) <= largest_col:
                continue

            x_text = row[x_col].strip()
            char = row[char_col].strip()
            y_text = row[y_col].strip()

            if not x_text and not char and not y_text:
                continue

            try:
                x = int(x_text)
                y = int(y_text)
            except ValueError:
                raise ValueError(f"Invalid coordinate on row {i}")

            if x < 0 or y < 0:
                raise ValueError(f"Invalid coordinate on row {i}")

            if char:
                pts.append((x, char, y))

        if pts:
            return pts
        raise ValueError("Matching table has no data rows")

    raise ValueError("No matching coordinate table found")


def load_points(url: str) -> list[tuple[int, str, int]]:
    request = Request(get_export_url(url), headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8")
    return parse_points_from_html(html)


def render_grid(pts: list[tuple[int, str, int]]) -> str:
    if not pts:
        raise ValueError("No points to render")

    max_x = max(x for x, _, _ in pts)
    max_y = max(y for _, _, y in pts)
    grid = [[" " for _ in range(max_x + 1)] for _ in range(max_y + 1)]

    for x, char, y in pts:
        grid[y][x] = char

    return "\n".join("  ".join(row) for row in reversed(grid))


def print_secret_message(url):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    pts = load_points(url)
    print(render_grid(pts))


def _export_url(url):
    return get_export_url(url)


def parse_html_points(html):
    return parse_points_from_html(html)


def print_grid_from_google_doc(url):
    print_secret_message(url)


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else input("Paste your Google Docs URL: ")
    print_secret_message(url)


if __name__ == "__main__":
    main()
