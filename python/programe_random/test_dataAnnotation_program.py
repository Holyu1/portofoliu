import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import dataAnnotation_program as dap


F_POINTS = [
    (3, "▀", 2),
    (0, "█", 2),
    (2, "▀", 1),
    (0, "█", 0),
    (1, "▀", 2),
    (0, "█", 1),
    (2, "▀", 2),
    (1, "▀", 1),
]

H_POINTS = [
    (0, "█", 0), (0, "█", 1), (0, "█", 2),
    (1, "▀", 1), (2, "▀", 1),
    (3, "█", 0), (3, "█", 1), (3, "█", 2),
]


class RenderGridTests(unittest.TestCase):
    def test_official_f_exact_output(self):
        self.assertEqual(dap.render_grid(F_POINTS), "█  ▀  ▀  ▀\n█  ▀  ▀   \n█         ")

    def test_different_letter_is_not_hardcoded(self):
        self.assertEqual(dap.render_grid(H_POINTS), "█        █\n█  ▀  ▀  █\n█        █")

    def test_empty_points_rejected(self):
        with self.assertRaisesRegex(ValueError, "No points"):
            dap.render_grid([])

    def test_arbitrary_wide_and_tall_grid(self):
        rendered = dap.render_grid([(0, "A", 0), (120, "Z", 15)])
        lines = rendered.split("\n")
        self.assertEqual(len(lines), 16)
        self.assertTrue(all(len(line) == 361 for line in lines))
        self.assertEqual(lines[15][0], "A")
        self.assertEqual(lines[0][360], "Z")

    def test_corner_orientation(self):
        points = [(0, "A", 2), (2, "B", 2), (0, "C", 0), (2, "D", 0)]
        self.assertEqual(dap.render_grid(points), "A     B\n       \nC     D")

    def test_duplicate_coordinate_later_row_wins(self):
        points = [(1, "A", 1), (1, "Z", 1)]
        self.assertEqual(dap.render_grid(points), "   Z\n    ")


class UrlNormalizationTests(unittest.TestCase):
    def test_published_url(self):
        url = "https://docs.google.com/document/d/e/ABC123/pub"
        self.assertEqual(dap.get_export_url(url), "https://docs.google.com/document/d/e/ABC123/pub")
        self.assertEqual(dap._export_url(url), "https://docs.google.com/document/d/e/ABC123/pub")

    def test_published_url_query_and_fragment(self):
        url = "  'https://docs.google.com/document/d/e/ABC123/pub?embedded=true#part'  "
        self.assertEqual(dap.get_export_url(url), "https://docs.google.com/document/d/e/ABC123/pub")

    def test_standard_edit_url(self):
        url = "https://docs.google.com/document/d/XYZ789/edit?usp=sharing"
        self.assertEqual(dap.get_export_url(url), "https://docs.google.com/document/d/XYZ789/export?format=html")

    def test_standard_view_and_bare_urls(self):
        self.assertEqual(dap.get_export_url("https://docs.google.com/document/d/XYZ789/view"), "https://docs.google.com/document/d/XYZ789/export?format=html")
        self.assertEqual(dap.get_export_url("https://docs.google.com/document/d/XYZ789"), "https://docs.google.com/document/d/XYZ789/export?format=html")

    def test_invalid_url_rejected(self):
        with self.assertRaisesRegex(ValueError, "valid Google Docs"):
            dap.get_export_url("https://example.com/document/d/ABC123/edit")

    def test_www_and_http_urls(self):
        self.assertEqual(
            dap.get_export_url("http://www.docs.google.com/document/d/ABC/edit"),
            "https://docs.google.com/document/d/ABC/export?format=html",
        )

    def test_missing_scheme_rejected(self):
        with self.assertRaisesRegex(ValueError, "valid Google Docs"):
            dap.get_export_url("docs.google.com/document/d/ABC/edit")

    def test_ftp_url_rejected(self):
        with self.assertRaisesRegex(ValueError, "valid Google Docs"):
            dap.get_export_url("ftp://docs.google.com/document/d/ABC/edit")

    def test_malformed_url_rejected(self):
        with self.assertRaisesRegex(ValueError, "valid Google Docs"):
            dap.get_export_url("https://[broken/document/d/ABC/edit")


class HtmlParsingTests(unittest.TestCase):
    def test_reordered_columns_and_varied_headers(self):
        html = """
        <h1>Example</h1>
        <table><tr><td>Unrelated</td><td>table</td></tr></table>
        <table>
          <tr><th>Y_coordinate</th><th>Unicode Character</th><th>X Coord</th></tr>
          <tr><td>2</td><td>B</td><td>3</td></tr>
          <tr><td>1</td><td>A</td><td>0</td></tr>
          <tr><td></td><td></td><td></td></tr>
        </table>
        """
        expected = [(3, "B", 2), (0, "A", 1)]
        self.assertEqual(dap.parse_points_from_html(html), expected)
        self.assertEqual(dap.parse_html_points(html), expected)

    def test_nested_table_is_safe(self):
        html = """
        <table>
          <tr><th>x-coordinate</th><th>Character</th><th>y-coordinate</th></tr>
          <tr><td>1<table><tr><td>nested</td></tr></table></td><td>N</td><td>2</td></tr>
        </table>
        """
        self.assertEqual(dap.parse_points_from_html(html), [(1, "N", 2)])

    def test_alias_x_character_y_headers(self):
        html = """
        <table><tr><th>X</th><th>char</th><th>y</th></tr>
        <tr><td>4</td><td>░</td><td>5</td></tr></table>
        """
        self.assertEqual(dap.parse_points_from_html(html), [(4, "░", 5)])

    def test_duplicate_coordinates_later_row_wins(self):
        html = """
        <table><tr><th>x-coordinate</th><th>character</th><th>y-coordinate</th></tr>
        <tr><td>1</td><td>A</td><td>1</td></tr>
        <tr><td>1</td><td>Z</td><td>1</td></tr></table>
        """
        self.assertEqual(dap.parse_points_from_html(html), [(1, "A", 1), (1, "Z", 1)])

    def test_html_entities_decode_in_character_cells(self):
        html = """
        <table><tr><th>x-coordinate</th><th>character</th><th>y-coordinate</th></tr>
        <tr><td>0</td><td>&#9608;</td><td>0</td></tr></table>
        """
        self.assertEqual(dap.parse_points_from_html(html), [(0, "█", 0)])


class NetworkAndEntryPointTests(unittest.TestCase):
    def test_load_points_fetches_utf8_with_user_agent(self):
        html = """
        <table><tr><th>x-coordinate</th><th>Character</th><th>y-coordinate</th></tr>
        <tr><td>0</td><td>█</td><td>0</td></tr></table>
        """.encode("utf-8")

        response = unittest.mock.Mock()
        response.read.return_value = html
        response.__enter__ = lambda self: self
        response.__exit__ = lambda *args: None

        with patch("dataAnnotation_program.urlopen", return_value=response) as mocked_urlopen:
            points = dap.load_points("https://docs.google.com/document/d/e/ABC123/pub")

        self.assertEqual(points, [(0, "█", 0)])
        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://docs.google.com/document/d/e/ABC123/pub")
        self.assertEqual(request.headers["User-agent"], "Mozilla/5.0")
        self.assertEqual(mocked_urlopen.call_args.kwargs["timeout"], 30)

    def test_primary_function_prints_only_grid(self):
        output = io.StringIO()
        with patch.object(dap, "load_points", return_value=F_POINTS):
            with redirect_stdout(output):
                dap.print_secret_message("https://example.invalid/document")
        self.assertEqual(output.getvalue(), "█  ▀  ▀  ▀\n█  ▀  ▀   \n█         \n")

    def test_print_grid_alias(self):
        with patch.object(dap, "print_secret_message") as print_message:
            dap.print_grid_from_google_doc("https://docs.google.com/document/d/e/ABC123/pub")
        print_message.assert_called_once_with("https://docs.google.com/document/d/e/ABC123/pub")

    def test_cli_url_is_passed_to_primary_function(self):
        url = "https://docs.google.com/document/d/e/ABC123/pub"
        with patch.object(dap.sys, "argv", ["dataAnnotation_program.py", url]):
            with patch.object(dap, "print_secret_message") as print_message:
                dap.main()
        print_message.assert_called_once_with(url)

    def test_interactive_url_is_passed_to_primary_function(self):
        url = "https://docs.google.com/document/d/e/ABC123/pub"
        with patch.object(dap.sys, "argv", ["dataAnnotation_program.py"]):
            with patch("builtins.input", return_value=url):
                with patch.object(dap, "print_secret_message") as print_message:
                    dap.main()
        print_message.assert_called_once_with(url)


if __name__ == "__main__":
    unittest.main()

