import unittest

from intelligence import PreparednessAgent, parse_sachet_xml


SAMPLE_RSS = b'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:cap="urn:oasis:names:tc:emergency:cap:1.2">
  <channel><title>NDMA SACHET</title>
    <item>
      <title>Heavy rainfall warning for East Godavari</title>
      <link>https://sachet.ndma.gov.in/sample-alert</link>
      <description><![CDATA[Heavy rain is likely in selected locations. Follow district advice.]]></description>
      <pubDate>Thu, 03 Dec 2026 09:00:00 +0000</pubDate>
      <guid>sample-001</guid>
      <cap:event>Heavy Rain</cap:event>
      <cap:severity>Severe</cap:severity>
      <cap:areaDesc>East Godavari, Andhra Pradesh</cap:areaDesc>
      <cap:urgency>Expected</cap:urgency>
    </item>
    <item>
      <title>Heat advisory for another state</title>
      <description>Take precautions.</description>
      <pubDate>Thu, 03 Dec 2026 08:00:00 +0000</pubDate>
      <guid>sample-002</guid>
    </item>
  </channel>
</rss>'''


class OfficialAlertParsingTests(unittest.TestCase):
    def test_rss_item_extracts_cap_fields_and_link(self):
        alerts = parse_sachet_xml(SAMPLE_RSS)
        self.assertEqual(len(alerts), 2)
        first = alerts[0]
        self.assertEqual(first["id"], "sample-001")
        self.assertEqual(first["severity"], "Severe")
        self.assertEqual(first["event"], "Heavy Rain")
        self.assertEqual(first["area"], "East Godavari, Andhra Pradesh")
        self.assertTrue(first["link"].startswith("https://"))
        self.assertIn("2026-12-03T09:00:00", first["published"])

    def test_query_filters_area_and_title(self):
        alerts = parse_sachet_xml(SAMPLE_RSS, query="Andhra Pradesh")
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["id"], "sample-001")

    def test_non_http_link_is_not_returned(self):
        xml = b'''<rss><channel><item><title>Test</title><link>javascript:alert(1)</link></item></channel></rss>'''
        alert = parse_sachet_xml(xml)[0]
        self.assertIsNone(alert["link"])


class PreparednessAgentTests(unittest.TestCase):
    def setUp(self):
        self.agent = PreparednessAgent()
        self.households = [
            {"id": 1, "owner_name": "Demo Owner", "village": "Demo Hamlet", "contact": "9000000000",
             "lat": 16.6, "lon": 82.2, "animals": {"cow": 2, "goat": 3},
             "special_needs": "One cow needs medication", "owner_consent": True},
            {"id": 2, "owner_name": "Another Owner", "village": "Demo East", "contact": "",
             "lat": 16.61, "lon": 82.21, "animals": {"chicken": 10},
             "special_needs": "", "owner_consent": False},
        ]
        self.shelters = [
            {"id": 1, "name": "Demo Shelter", "capacity_units": 30, "occupied_units": 5,
             "water_available": True, "feed_available": False, "vet_available": True},
        ]
        self.vehicles = [
            {"id": 1, "name": "Demo Vehicle", "capacity_units": 20, "available": True},
        ]

    def test_flood_brief_uses_flood_checklist_and_gaps(self):
        result = self.agent.run(self.households, self.shelters, self.vehicles,
                                "Heavy flood warning", "Severe", "ndma_sachet", "en")
        self.assertEqual(result["hazard_category"], "Flood / inundation")
        self.assertTrue(result["alert_source_official"])
        self.assertTrue(result["simulation_only"])
        self.assertGreaterEqual(result["summary"]["animals"], 15)
        self.assertIn("flood", [a["id"] for a in result["actions"]])
        self.assertTrue(any("consent" in g["title"].lower() for g in result["gaps"]))

    def test_telugu_translation_available(self):
        result = self.agent.run(self.households, self.shelters, self.vehicles,
                                "Cyclone warning", "Watch", "manual_demo", "te")
        self.assertEqual(result["language"], "te")
        self.assertTrue(any("జిల్లా" in a["text"] for a in result["actions"]))

    def test_hindi_translation_available(self):
        result = self.agent.run(self.households, self.shelters, self.vehicles,
                                "Cyclone warning", "Watch", "manual_demo", "hi")
        self.assertEqual(result["language"], "hi")
        self.assertTrue(any("जिला" in a["text"] for a in result["actions"]))

    def test_invalid_language_falls_back_to_english(self):
        result = self.agent.run(self.households, self.shelters, self.vehicles,
                                "Unknown event", "Watch", "manual_demo", "xx")
        self.assertEqual(result["language"], "en")


if __name__ == "__main__":
    unittest.main()
