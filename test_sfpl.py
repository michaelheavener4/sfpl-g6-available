#!/usr/bin/env python3
"""Unit tests for sfpl_g6_available.py and build_data.py (stdlib only)."""

from __future__ import annotations

import http.client
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import build_data
import sfpl_g6_available as scraper


class ScraperTests(unittest.TestCase):
    def test_parse_browse_page_preserves_inline_year(self):
        html = """
        <div>Call Nos (1-2 of 2)</div>
        <table>
          <tr class="browseEntry">
            <td class="browseEntryData"><a href="/record=b1">005.13 P99</a> : Python Tricks</td>
            <td><img alt="BOOK"></td>
            <td class="browseEntryYear">2024</td>
          </tr>
          <tr class="browseEntry">
            <td class="browseEntryData"><a href="/record=b2">F AUSTEN</a></td>
          </tr>
          <tr class="browseSubEntry">
            <td class="browseSubEntryData">Pride and Prejudice / Jane Austen</td>
            <td><img alt="BOOK"></td>
            <td class="browseSubEntryYear">c2003</td>
          </tr>
          <tr class="browseSubEntry">
            <td class="browseSubEntryData">Pride and Prejudice / Jane Austen</td>
            <td><img alt="BOOK"></td>
            <td class="browseSubEntryYear">c2003</td>
          </tr>
        </table>
        """
        groups, total = scraper.parse_browse_page(html)
        self.assertEqual(total, 2)
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[0]["inline_year"], "2024")

        rows = scraper.dedupe_book_rows(groups)
        self.assertEqual(len(rows), 2)
        by_call = {r["call"]: r for r in rows}
        self.assertEqual(by_call["005.13 P99"]["year"], "2024")
        self.assertEqual(by_call["005.13 P99"]["copies_listed"], 1)
        self.assertEqual(by_call["F AUSTEN"]["copies_listed"], 2)
        self.assertEqual(by_call["F AUSTEN"]["title"], "Pride and Prejudice")

    def test_pick_metadata_rejects_mismatched_single_candidate(self):
        wrong = [{"title": "Completely Unrelated Cookbook", "authors": ["Chef"]}]
        self.assertIsNone(scraper.pick_metadata(wrong, "Quantum Mechanics"))

        right = [{"title": "Quantum Mechanics", "authors": ["Dirac"]}]
        picked = scraper.pick_metadata(right, "Quantum Mechanics : A Primer")
        self.assertIsNotNone(picked)
        self.assertEqual(picked["title"], "Quantum Mechanics")

    def test_client_retries_on_http_exception(self):
        client = scraper.Client(delay=0)
        resp_mock = mock.MagicMock()
        resp_mock.__enter__.return_value.read.return_value = b"ok"

        with (
            mock.patch.object(
                client.opener,
                "open",
                side_effect=[
                    http.client.RemoteDisconnected("closed"),
                    resp_mock,
                ],
            ) as open_mock,
            mock.patch("sfpl_g6_available.time.sleep"),
        ):
            result = client.get("https://example.test/")
        self.assertEqual(result, "ok")
        self.assertEqual(open_mock.call_count, 2)


class BuildDataTests(unittest.TestCase):
    def test_collection_of(self):
        self.assertEqual(build_data.collection_of("M ABRAMS M"), "Mystery")
        self.assertEqual(build_data.collection_of("SF ABERCROM"), "Sci-Fi & Fantasy")
        self.assertEqual(build_data.collection_of("F AUSTEN"), "Fiction")
        self.assertEqual(build_data.collection_of("006.3 Y907i"), "Nonfiction")
        self.assertEqual(build_data.collection_of("TEEN SF PULL"), "Teen")
        self.assertEqual(build_data.collection_of("J567.9 DINO"), "Juvenile")
        self.assertEqual(build_data.collection_of("RO SMITH"), "Romance")
        self.assertEqual(build_data.collection_of("B OBAMA"), "Biography")
        self.assertEqual(build_data.collection_of("GN WATCH"), "Graphic novels")
        self.assertEqual(build_data.collection_of("FRENCH F CAMUS"), "Other")

    def test_build_data_preserves_generated_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "in.csv"
            out_path = Path(tmp) / "data.js"
            csv_path.write_text(
                "title,author,call_number,catalog_call_number,format,availability,"
                "copies_listed_at_branch,branch,year,metadata_source\n"
                "The Heroes,Abercrombie,SF ABERCROM,SF ABERCROM,Book,"
                "AT_LEAST_ONE_COPY_AVAILABLE_AT_BRANCH,2,G6,c2011,bibliocommons\n",
                encoding="utf-8",
            )
            with mock.patch(
                "sys.argv",
                ["build_data.py", str(csv_path), str(out_path), "--generated", "2026-11-04"],
            ):
                rc = build_data.main()
            self.assertEqual(rc, 0)
            content = out_path.read_text(encoding="utf-8")
            meta_json = content.split("window.G6_META = ", 1)[1].split(";\nwindow.G6_BOOKS", 1)[0]
            meta = json.loads(meta_json)
            self.assertEqual(meta["generated"], "2026-11-04")
            self.assertEqual(meta["collections"], {"Sci-Fi & Fantasy": 1})


if __name__ == "__main__":
    unittest.main()
