import unittest
from xml.etree import ElementTree

from orbital_stats import heatmap, tracker

XML = {"svg": "http://www.w3.org/2000/svg"}
CALENDAR = {
    "totalContributions": 8,
    "weeks": [{"contributionDays": [
        {"date": "2026-08-02", "contributionCount": 0},
        {"date": "2026-08-03", "contributionCount": 8},
    ]}],
}


class AssetsTest(unittest.TestCase):
    def test_graph_displays_known_values_without_painting_a_background(self):
        svg = ElementTree.fromstring(heatmap(CALENDAR))
        rects = svg.findall("svg:rect", XML)
        self.assertEqual([node.get("class") for node in rects][:2], ["l0", "l4"])
        self.assertEqual(rects[1].find("svg:title", XML).text, "03/08/2026: 8")
        self.assertTrue(all(rect.get("width") == "12" for rect in rects))
        style = svg.find("svg:style", XML).text
        self.assertIn("prefers-reduced-motion", style)
        self.assertIn("prefers-color-scheme:dark", style)

    def test_empty_calendar_preserves_previous_output(self):
        with self.assertRaises(ValueError):
            heatmap({"weeks": [], "totalContributions": 0})

    def test_summary_displays_real_counts(self):
        svg = ElementTree.fromstring(tracker(CALENDAR, 10, 3))
        self.assertEqual([t.text for t in svg.findall("svg:text", XML) if t.get("class") == "value"], ["10", "3", "8"])


if __name__ == "__main__":
    unittest.main()
