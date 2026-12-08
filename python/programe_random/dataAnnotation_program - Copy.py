import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlparse
from urllib.request import Request, urlopen


class TableParser(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.table_depth = 0
        self.table = None
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            if self.table_depth == 0:
                self.table = []
            self.table_depth += 1
        elif tag == "tr" and self.table_depth == 1 and self.table is not None:
            self.row = []
        elif tag in ("td", "th") and self.table_depth == 1 and self.row is not None:
            self.cell = []

    def handle_data(self, data):
        if self.table_depth == 1 and self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.table_depth == 1 and self.cell is not None:
            if self.row is not None:
                self.row.append("".join(self.cell).strip())
            self.cell = None
        elif tag == "tr" and self.table_depth == 1 and self.row is not None:
            if self.table is not None:
                self.table.append(self.row)
            self.row = None
        elif tag == "table":
            if self.table_depth == 1 and self.table is not None:
                self.tables.append(self.table)
                self.table = None
            if self.table_depth > 0:
                self.table_depth -= 1


def _normalise_header(header: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", header.lower()).strip()


def _header_index(headers, aliases):
    for index, header in enumerate(headers):
        if header in aliases:
            return index
    return None


def _strip_url_quotes(docs_url: str) -> str:
    return docs_url.strip().strip("\"'").strip()


def _export_url(docs_url: str) -> str:
    url = _strip_url_quotes(docs_url)
    parsed = urlparse(url)

    host = (parsed.hostname or "").lower()
    if host not in ("docs.google.com", "www.docs.google.com"):
        raise ValueError("Paste a valid Google Docs URL.")

    published_match = re.search(r"^/document/d/e/([^/?]+)", parsed.path)
    if published_match:
        return (
            f"https://docs.google.com/document/d/e/"
            f"{published_match.group(1)}/pub"
        )

    normal_match = re.search(r"^/document/d/([^/?]+)", parsed.path)
    if normal_match:
        return (
            f"https://docs.google.com/document/d/{normal_match.group(1)}"
            "/export?format=html"
        )

    raise ValueError("Paste a valid Google Docs URL.")


def parse_points_from_html(document_html: str) -> list[tuple[int, str, int]]:
    parser = TableParser()
    parser.feed(document_html)

    x_aliases = {"x coordinate", "x-coordinate", "x coord", "x"}
    char_aliases = {"character", "char", "unicode character"}
    y_aliases = {"y coordinate", "y-coordinate", "y coord", "y"}

    for table in parser.tables:
        if not table:
            continue

        headers = [_normalise_header(header) for header in table[0]]
        x_index = _header_index(headers, x_aliases)
        char_index = _header_index(headers, char_aliases)
        y_index = _header_index(headers, y_aliases)

        if x_index is None or char_index is None or y_index is None:
            continue

        points = []
        for row_number, row in enumerate(table[1:], start=2):
            if len(row) <= max(x_index, char_index, y_index):
                continue

            x_text = row[x_index].strip()
            char = row[char_index].strip()
            y_text = row[y_index].strip()

            if not x_text and not char and not y_text:
                continue

            try:
                x = int(x_text)
                y = int(y_text)
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Row {row_number} has an invalid X-coordinate or Y-coordinate. "
                    "Coordinates must be integers."
                ) from error

            if x < 0 or y < 0:
                raise ValueError(
                    f"Row {row_number} has a negative coordinate. "
                    "Coordinates must be at least 0."
                )

            if char:
                points.append((x, char, y))

        if points:
            return points
        raise ValueError("The matching table has no data rows.")

    raise ValueError(
        "No table found with X-coordinate, character, and Y-coordinate columns."
    )


def parse_html_points(document_html: str) -> list:
    return parse_points_from_html(document_html)


def load_points(docs_url: str) -> list[tuple[int, str, int]]:
    export_url = _export_url(docs_url)
    request = Request(export_url, headers={"User-Agent": "Mozilla/5.0"})

    with urlopen(request, timeout=30) as response:
        document_html = response.read().decode("utf-8")

    return parse_points_from_html(document_html)


def render_grid(points: list[tuple[int, str, int]]) -> str:
    if not points:
        raise ValueError("No points to render.")

    max_x = max(x for x, _, _ in points)
    max_y = max(y for _, _, y in points)

    grid = [[" " for _ in range(max_x + 1)] for _ in range(max_y + 1)]
    for x, char, y in points:
        grid[y][x] = char

    return "\n".join("".join(grid[y]) for y in range(max_y, -1, -1))


def print_grid_from_google_doc(docs_url: str) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    points = load_points(docs_url)
    print(render_grid(points))


def print_secret_message(docs_url: str) -> None:
    print_grid_from_google_doc(docs_url)


def main() -> None:
    if len(sys.argv) > 1:
        docs_url = sys.argv[1]
    else:
        docs_url = input("Paste your Google Docs URL: ")

    print_grid_from_google_doc(docs_url)


if __name__ == "__main__":
    main()
