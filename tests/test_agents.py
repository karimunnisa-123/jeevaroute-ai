import unittest

from agents import (
    AnimalInventoryAgent,
    LogisticsAgent,
    ShelterMatchingAgent,
    animal_units,
    parse_inventory_rules,
    ResourceAllocationAgent,
)


class AgentTests(unittest.TestCase):
    def test_english_inventory_extraction(self):
        self.assertEqual(parse_inventory_rules("We have 3 cows and five goats."), {"cow": 3, "goat": 5})

    def test_telugu_inventory_extraction(self):
        self.assertEqual(parse_inventory_rules("మూడు ఆవులు మరియు ఐదు మేకలు"), {"cow": 3, "goat": 5})

    def test_hindi_inventory_extraction(self):
        self.assertEqual(parse_inventory_rules("तीन गाय और दो बकरी"), {"cow": 3, "goat": 2})

    def test_inventory_agent_requires_confirmation(self):
        result = AnimalInventoryAgent().run("2 buffaloes and 4 goats")
        self.assertEqual(result["animals"], {"buffalo": 2, "goat": 4})
        self.assertTrue(result["human_confirmation_required"])

    def test_animal_units_weight_livestock(self):
        self.assertEqual(animal_units({"cow": 2, "goat": 3}), 9.0)

    def test_shelter_matching_excludes_unsupported_species(self):
        household = {"lat": 16.6, "lon": 82.2, "animals": {"buffalo": 1}}
        shelters = [{
            "id": 1, "lat": 16.61, "lon": 82.21, "capacity_units": 20,
            "occupied_units": 0, "species_supported": ["cow", "goat"],
            "water_available": True, "feed_available": True, "vet_available": True,
        }]
        self.assertEqual(ShelterMatchingAgent().run(household, shelters), [])

    def test_logistics_returns_manual_review_when_no_vehicle(self):
        household = {"animals": {"cow": 4}}
        result = LogisticsAgent().run(household, [{"shelter": {"id": 1}, "score": 0.9,
            "distance_km_approx": 2.0}], [{"id": 1, "available": True, "capacity_units": 5}])
        self.assertEqual(result["status"], "manual_review")


    def test_global_optimizer_assigns_unique_vehicles_and_respects_shared_shelter_capacity(self):
        households = [
            {"id": 1, "owner_name": "A", "village": "X", "lat": 16.60, "lon": 82.20,
             "animals": {"goat": 2}, "owner_consent": True, "special_needs": ""},
            {"id": 2, "owner_name": "B", "village": "Y", "lat": 16.61, "lon": 82.21,
             "animals": {"goat": 2}, "owner_consent": True, "special_needs": ""},
        ]
        shelters = [{
            "id": 1, "name": "Only Shelter", "village": "Z", "lat": 16.60, "lon": 82.20,
            "capacity_units": 3, "occupied_units": 0, "species_supported": ["goat"],
            "water_available": True, "feed_available": True, "vet_available": False,
        }]
        vehicles = [
            {"id": 1, "name": "Van 1", "available": True, "capacity_units": 2},
            {"id": 2, "name": "Van 2", "available": True, "capacity_units": 2},
        ]
        result = ResourceAllocationAgent().run(households, shelters, vehicles)
        self.assertEqual(result["summary"]["proposed"], 1)
        self.assertEqual(result["summary"]["unallocated"], 1)
        self.assertEqual(len({x["vehicle_id"] for x in result["assignments"]}), 1)
        self.assertLessEqual(result["summary"]["total_animal_units_allocated"], 3)

    def test_global_optimizer_requires_vet_shelter_for_explicit_medication_note(self):
        household = {"id": 1, "owner_name": "A", "village": "X", "lat": 16.6, "lon": 82.2,
                     "animals": {"cow": 1}, "owner_consent": True,
                     "special_needs": "One cow needs routine medication"}
        shelters = [{
            "id": 1, "name": "No Vet", "village": "Z", "lat": 16.6, "lon": 82.2,
            "capacity_units": 10, "occupied_units": 0, "species_supported": ["cow"],
            "water_available": True, "feed_available": True, "vet_available": False,
        }]
        vehicles = [{"id": 1, "name": "Carrier", "available": True, "capacity_units": 10}]
        result = ResourceAllocationAgent().run([household], shelters, vehicles)
        self.assertEqual(result["summary"]["proposed"], 0)
        self.assertIn("veterinary-support", result["unallocated"][0]["reason"])

    def test_global_optimizer_holds_household_without_consent(self):
        household = {"id": 7, "owner_name": "C", "village": "X", "lat": 16.6, "lon": 82.2,
                     "animals": {"goat": 1}, "owner_consent": False, "special_needs": ""}
        shelters = [{
            "id": 1, "name": "Shelter", "village": "Z", "lat": 16.6, "lon": 82.2,
            "capacity_units": 10, "occupied_units": 0, "species_supported": ["goat"],
            "water_available": True, "feed_available": True, "vet_available": False,
        }]
        vehicles = [{"id": 1, "name": "Carrier", "available": True, "capacity_units": 10}]
        result = ResourceAllocationAgent().run([household], shelters, vehicles)
        self.assertEqual(result["summary"]["proposed"], 0)
        self.assertIn("consent", result["unallocated"][0]["reason"].lower())

    def test_global_optimizer_prefers_care_attention_when_coverage_ties(self):
        households = [
            {"id": 1, "owner_name": "Standard", "village": "X", "lat": 16.6, "lon": 82.2,
             "animals": {"goat": 1}, "owner_consent": True, "special_needs": ""},
            {"id": 2, "owner_name": "Care", "village": "Y", "lat": 16.6, "lon": 82.2,
             "animals": {"goat": 1}, "owner_consent": True, "special_needs": "Needs medication"},
        ]
        shelters = [{
            "id": 1, "name": "Vet Shelter", "village": "Z", "lat": 16.6, "lon": 82.2,
            "capacity_units": 10, "occupied_units": 0, "species_supported": ["goat"],
            "water_available": True, "feed_available": True, "vet_available": True,
        }]
        vehicles = [{"id": 1, "name": "Carrier", "available": True, "capacity_units": 10}]
        result = ResourceAllocationAgent().run(households, shelters, vehicles)
        self.assertEqual(result["summary"]["proposed"], 1)
        self.assertEqual(result["assignments"][0]["household_id"], 2)

    def test_match_score_is_normalized(self):
        household = {"lat": 16.60, "lon": 82.20, "animals": {"goat": 2}}
        shelters = [{
            "id": 1, "name": "Test Shelter", "lat": 16.60, "lon": 82.20,
            "capacity_units": 10, "occupied_units": 0, "species_supported": ["goat"],
            "water_available": True, "feed_available": True, "vet_available": True,
        }]
        matches = ShelterMatchingAgent().run(household, shelters)
        self.assertEqual(len(matches), 1)
        self.assertGreaterEqual(matches[0]["score"], 0)
        self.assertLessEqual(matches[0]["score"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
