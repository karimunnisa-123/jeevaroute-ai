"""JeevaRoute AI: transparent, rule-based agent orchestration with optional Gemini extraction.

All locations, shelters, capacities and vehicles in the seed dataset are simulated.
This project is a hackathon prototype, not an operational emergency dispatch system.
"""
from __future__ import annotations

import json
import math
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any

SPECIES_WEIGHTS = {
    "cow": 3.0, "cows": 3.0, "buffalo": 4.0, "buffaloes": 4.0,
    "goat": 1.0, "goats": 1.0, "sheep": 1.0, "chicken": 0.2,
    "chickens": 0.2, "hen": 0.2, "hens": 0.2, "calf": 1.5,
    "calves": 1.5, "dog": 0.5, "dogs": 0.5,
}
CANONICAL_SPECIES = {
    "cows": "cow", "cow": "cow", "buffalo": "buffalo", "buffaloes": "buffalo",
    "goats": "goat", "goat": "goat", "sheep": "sheep", "chickens": "chicken",
    "chicken": "chicken", "hens": "chicken", "hen": "chicken", "calves": "calf",
    "calf": "calf", "dogs": "dog", "dog": "dog",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def animal_units(animals: dict[str, int]) -> float:
    return round(sum(max(0, int(n)) * SPECIES_WEIGHTS.get(s.lower(), 1.0) for s, n in animals.items()), 2)


def haversine_km(a: dict[str, Any], b: dict[str, Any]) -> float:
    """Approximate straight-line distance, never a road distance or route instruction."""
    lat1, lon1 = math.radians(float(a["lat"])), math.radians(float(a["lon"]))
    lat2, lon2 = math.radians(float(b["lat"])), math.radians(float(b["lon"]))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return round(6371 * 2 * math.asin(math.sqrt(h)), 1)


def parse_inventory_rules(text: str) -> dict[str, int]:
    """Conservative count extraction for English, Telugu and Hindi animal terms.

    This is a demo parser, not speech-to-text or a substitute for owner confirmation.
    It only records explicit count + species pairs.
    """
    aliases = {
        "cow": ["cow", "cows", "ఆవు", "ఆవులు", "ఆవుల", "गाय", "गायें", "गायों"],
        "buffalo": ["buffalo", "buffaloes", "గేదె", "గేదెలు", "గేదెల"],
        "goat": ["goat", "goats", "మేక", "మేకలు", "మేకల", "बकरी", "बकरियां"],
        "sheep": ["sheep", "గొర్రె", "గొర్రెలు", "भेड़"],
        "chicken": ["chicken", "chickens", "hen", "hens", "కోడి", "కోళ్లు", "కోళ్ళు", "मुर्गी", "मुर्गियां"],
        "calf": ["calf", "calves", "దూడ", "దూడలు"],
        "dog": ["dog", "dogs", "కుక్క", "కుక్కలు", "कुत्ता", "कुत्ते"],
    }
    number_words = {
        "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
        "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
        "ఒకటి": 1, "ఒక": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4,
        "ఐదు": 5, "ఆరు": 6, "ఏడు": 7, "ఎనిమిది": 8, "తొమ్మిది": 9, "పది": 10,
        "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5,
        "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    }
    found: dict[str, int] = {}
    normalized = (text or "").lower()
    for species, words in aliases.items():
        alternatives = "|".join(re.escape(word) for word in sorted(words, key=len, reverse=True))
        count_tokens = r"(?P<count>\d{1,4}|" + "|".join(re.escape(x) for x in sorted(number_words, key=len, reverse=True)) + r")"
        patterns = [rf"(?<![A-Za-z0-9]){count_tokens}\s*(?:{alternatives})(?![A-Za-z0-9])", rf"(?<![A-Za-z0-9])(?:{alternatives})\s*{count_tokens}(?![A-Za-z0-9])"]
        for pattern in patterns:
            for match in re.finditer(pattern, normalized):
                token = match.group("count")
                count = int(token) if token.isdigit() else number_words.get(token, 0)
                if count > 0:
                    found[species] = found.get(species, 0) + count
    return found


def gemini_extract_inventory(text: str) -> tuple[dict[str, int] | None, str | None]:
    """Optional server-side Gemini Interactions API structured extraction.

    The model is only asked to extract explicit counts. Safety checks, shelter matching,
    vehicle allocation and all final decisions remain deterministic / human-reviewed.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, None
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
    prompt = (
        "Extract only explicit animal counts from the household owner's message. "
        "Understand English, Telugu and Hindi. Return an object with one key named animals. "
        "Allowed species keys: cow, buffalo, goat, sheep, chicken, calf, dog. "
        "Values must be positive integer counts. Do not infer unstated counts or needs. "
        "If a species/count is uncertain, omit it. Owner confirmation will be required.\n"
        f"Owner message: {text}"
    )
    schema = {
        "type": "object",
        "properties": {
            "animals": {
                "type": "object",
                "properties": {
                    "cow": {"type": "integer", "minimum": 1},
                    "buffalo": {"type": "integer", "minimum": 1},
                    "goat": {"type": "integer", "minimum": 1},
                    "sheep": {"type": "integer", "minimum": 1},
                    "chicken": {"type": "integer", "minimum": 1},
                    "calf": {"type": "integer", "minimum": 1},
                    "dog": {"type": "integer", "minimum": 1},
                },
                "additionalProperties": False,
            }
        },
        "required": ["animals"],
        "additionalProperties": False,
    }
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    payload = {
        "model": model,
        "input": prompt,
        "response_format": {"type": "text", "mime_type": "application/json", "schema": schema},
    }
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key}, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
        output = result.get("output_text")
        if not output:
            raise ValueError("Gemini returned no structured output_text.")
        parsed = json.loads(output)
        animals = parsed.get("animals", {})
        cleaned = {str(k).lower(): int(v) for k, v in animals.items()
                   if str(k).lower() in {"cow", "buffalo", "goat", "sheep", "chicken", "calf", "dog"}
                   and int(v) > 0}
        return cleaned or None, None
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
        return None, f"Gemini extraction unavailable; local parser used ({type(exc).__name__})."


class AlertAgent:
    name = "Alert Agent"
    def run(self, alert_text: str, severity: str = "Watch") -> dict[str, Any]:
        text = (alert_text or "").strip()
        lowered = text.lower()
        hazard = "Cyclone" if "cyclone" in lowered else "Flood" if "flood" in lowered else "Heavy rain" if "rain" in lowered else "Local hazard"
        urgency = "Immediate review" if severity.lower() in {"warning", "emergency", "red"} else "Prepare" if severity.lower() in {"watch", "alert", "orange"} else "Monitor"
        return {
            "agent": self.name, "hazard": hazard, "severity": severity,
            "urgency": urgency, "summary": text[:280] or "No alert text supplied.",
            "source_status": "MANUAL / DEMO INPUT — NOT VERIFIED AGAINST AN OFFICIAL FEED",
            "next_step": "Cross-check the latest district and IMD / SDMA instructions before any real-world action.",
        }


class AnimalInventoryAgent:
    name = "Animal Inventory Agent"
    def run(self, message: str) -> dict[str, Any]:
        animals, warning = gemini_extract_inventory(message)
        method = "Gemini structured extraction" if animals else "Local rule-based extraction"
        if not animals:
            animals = parse_inventory_rules(message)
        return {
            "agent": self.name, "animals": animals or {},
            "animal_units": animal_units(animals or {}), "method": method,
            "confidence": "review required" if animals else "no counts identified",
            "warning": warning or (None if animals else "No explicit animal counts found. Please enter species and counts manually."),
            "human_confirmation_required": True,
        }


VETERINARY_KEYWORDS = (
    "medication", "medicine", "medicines", "vet", "veterinary", "injur",
    "sick", "ill", "treatment", "wound", "disease", "ಮದ್ದು", "మందు",
    "వైద్య", "అనారోగ్య", "दवा", "बीमार", "चिकित्सा", "घायल",
)


def requires_veterinary_support(special_needs: str) -> bool:
    """Return true only when owner-entered notes explicitly mention veterinary care."""
    text = (special_needs or "").casefold()
    return any(keyword.casefold() in text for keyword in VETERINARY_KEYWORDS)


class ShelterMatchingAgent:
    name = "Shelter Matching Agent"
    def run(self, household: dict[str, Any], shelters: list[dict[str, Any]]) -> list[dict[str, Any]]:
        animals = household["animals"]
        units = animal_units(animals)
        ranked = []
        for shelter in shelters:
            supported = set(shelter["species_supported"])
            unsupported = [species for species, count in animals.items() if count > 0 and species not in supported]
            remaining = max(0.0, float(shelter["capacity_units"]) - float(shelter["occupied_units"]))
            distance = haversine_km(household, shelter)
            enough_capacity = remaining >= units
            compatible = not unsupported
            vet_required = requires_veterinary_support(household.get("special_needs", ""))
            vet_compatible = (not vet_required) or bool(shelter.get("vet_available"))
            if not compatible or not enough_capacity or not vet_compatible:
                continue
            # Weighted score is explainable: fit, capacity headroom, care and proximity.
            capacity_score = min(1.0, remaining / max(units, 1.0))
            care_score = (0.25 / 3) * sum(bool(shelter[k]) for k in ("water_available", "feed_available", "vet_available"))
            proximity_score = max(0.0, 1 - distance / 100)
            # Weighted score totals 1.00: hard-gated species fit (0.35), capacity (0.25), care (0.25), proximity (0.15).
            score = round(0.35 + 0.25 * capacity_score + care_score + 0.15 * proximity_score, 3)
            ranked.append({
                "shelter": shelter, "score": score, "distance_km_approx": distance,
                "remaining_units": round(remaining, 2), "animal_units_needed": units,
                "reasons": ["supports all listed species", "has sufficient demo capacity",
                            "water available" if shelter["water_available"] else "water status needs confirmation",
                            "feed available" if shelter["feed_available"] else "feed status needs confirmation",
                            "veterinary support required and listed" if vet_required else ("veterinary support listed" if shelter["vet_available"] else "no veterinary support listed")],
            })
        return sorted(ranked, key=lambda x: x["score"], reverse=True)


class LogisticsAgent:
    name = "Logistics Agent"
    def vehicle_candidates(self, units: float, vehicles: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Return every currently available vehicle that meets the demo capacity gate."""
        candidates = [v for v in vehicles if v.get("available") and float(v["capacity_units"]) >= units]
        return sorted(candidates, key=lambda v: (float(v["capacity_units"]), int(v.get("id", 0))))

    def choose_vehicle(self, units: float, vehicles: list[dict[str, Any]]) -> dict[str, Any] | None:
        candidates = self.vehicle_candidates(units, vehicles)
        return candidates[0] if candidates else None

    def run(self, household: dict[str, Any], matches: list[dict[str, Any]], vehicles: list[dict[str, Any]]) -> dict[str, Any]:
        units = animal_units(household["animals"])
        vehicle = self.choose_vehicle(units, vehicles)
        if not matches:
            return {"agent": self.name, "status": "manual_review", "reason": "No listed shelter meets species-compatibility and capacity rules."}
        if not vehicle:
            return {"agent": self.name, "status": "manual_review", "reason": "No available demo vehicle has enough listed capacity."}
        best = matches[0]
        return {
            "agent": self.name, "status": "proposed", "shelter_id": best["shelter"]["id"],
            "vehicle_id": vehicle["id"], "distance_km_approx": best["distance_km_approx"],
            "matching_score": best["score"],
            "caveat": "Straight-line demo distance only. No road, bridge, flood-depth or live traffic data. Dispatcher must verify route and vehicle suitability.",
        }


class RecoveryAgent:
    name = "Recovery Agent"
    def run(self, household: dict[str, Any]) -> dict[str, Any]:
        return {
            "agent": self.name,
            "checklist": [
                "Confirm animal count and identification with the owner",
                "Record condition, medicines and special care needs",
                "Get owner consent and record a contact person",
                "Confirm shelter acceptance and actual capacity",
                "Record arrival and handover acknowledgement",
                "Schedule owner reunification and close only after confirmation",
            ],
            "status": "reunification_not_started",
        }


class ResourceAllocationAgent:
    """Jointly allocates shelters and vehicles across a batch of households.

    Objective order: maximize the number of households served, then favor cases
    with explicit care-attention needs, then maximize match quality. This is a
    planning aid only; it does not perform clinical triage or authorize dispatch.
    """
    name = "Resource Allocation Agent"

    def __init__(self):
        self.matcher = ShelterMatchingAgent()
        self.logistics = LogisticsAgent()

    @staticmethod
    def care_attention(household: dict[str, Any]) -> dict[str, Any]:
        notes = str(household.get("special_needs", "") or "").strip()
        vet_required = requires_veterinary_support(notes)
        animals = household.get("animals", {}) or {}
        large_stock = int(animals.get("cow", 0)) + int(animals.get("buffalo", 0)) + int(animals.get("calf", 0))
        total_animals = sum(max(0, int(v)) for v in animals.values())
        points = (35 if vet_required else 0) + (8 if notes else 0) + (5 if large_stock else 0) + (4 if total_animals >= 8 else 0)
        flags = []
        if vet_required:
            flags.append("Owner-entered note explicitly mentions veterinary/medical care")
        if large_stock:
            flags.append("Large-livestock handling may need confirmation")
        if not flags and notes:
            flags.append("Owner supplied special-care notes; dispatcher should review")
        if not flags:
            flags.append("No special-care flag detected in the submitted notes")
        return {
            "points": points, "vet_required": vet_required,
            "flags": flags, "label": "Care review needed" if vet_required or notes else "Standard review",
            "disclaimer": "Care-attention points are transparent workflow flags, not a medical risk score or triage decision.",
        }

    def _candidates(self, household: dict[str, Any], shelters: list[dict[str, Any]],
                    vehicles: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], str | None]:
        if not household.get("owner_consent"):
            return [], "Owner consent is not recorded; this case is held from resource allocation."
        animals = household.get("animals", {}) or {}
        if not animals or animal_units(animals) <= 0:
            return [], "No confirmed animal inventory is available."
        units = animal_units(animals)
        matches = self.matcher.run(household, shelters)
        if not matches:
            if requires_veterinary_support(household.get("special_needs", "")):
                return [], "No shelter meets species, capacity and explicitly requested veterinary-support requirements."
            return [], "No shelter meets the listed species-compatibility and capacity requirements."
        candidates = []
        feasible_vehicles = self.logistics.vehicle_candidates(units, vehicles)
        for match in matches:
            shelter = match["shelter"]
            for vehicle in feasible_vehicles:
                capacity = max(float(vehicle["capacity_units"]), 0.1)
                vehicle_fit = max(0.0, min(1.0, units / capacity))
                quality = round(0.82 * float(match["score"]) + 0.18 * vehicle_fit, 4)
                candidates.append({
                    "shelter_id": int(shelter["id"]), "shelter_name": shelter["name"],
                    "shelter_village": shelter.get("village", ""),
                    "vehicle_id": int(vehicle["id"]), "vehicle_name": vehicle["name"],
                    "animal_units": units, "shelter_score": float(match["score"]),
                    "vehicle_fit_score": round(vehicle_fit, 3), "quality_score": quality,
                    "distance_km_approx": match["distance_km_approx"],
                    "remaining_units_at_preview": match["remaining_units"],
                    "reasons": list(match["reasons"]) + [
                        f"Vehicle capacity fits {units:.1f} demo units",
                        f"Vehicle capacity utilization would be {vehicle_fit * 100:.0f}%",
                    ],
                })
        if not candidates:
            return [], "Compatible shelter(s) exist, but no currently available vehicle has enough listed demo capacity."
        candidates.sort(key=lambda c: (-c["quality_score"], c["shelter_id"], c["vehicle_id"]))
        return candidates, None

    @staticmethod
    def _better(left: tuple, right: tuple) -> bool:
        """Compare optimizer states lexicographically, with stable tie-breaking."""
        if left[0] != right[0]:
            return left[0] > right[0]
        if left[1] != right[1]:
            return left[1] > right[1]
        if abs(left[2] - right[2]) > 1e-9:
            return left[2] > right[2]
        return tuple(str(x) for x in left[3]) < tuple(str(x) for x in right[3])

    def run(self, households: list[dict[str, Any]], shelters: list[dict[str, Any]],
            vehicles: list[dict[str, Any]]) -> dict[str, Any]:
        """Return a non-mutating global allocation preview for the supplied snapshot."""
        prepared = []
        unallocated = []
        for household in households:
            attention = self.care_attention(household)
            candidates, reason = self._candidates(household, shelters, vehicles)
            item = {"household": household, "attention": attention, "candidates": candidates}
            prepared.append(item)
            if reason:
                unallocated.append({
                    "household_id": household.get("id"),
                    "owner_name": household.get("owner_name", "Unknown"),
                    "village": household.get("village", ""),
                    "reason": reason, "care_attention": attention,
                })

        # Fail-first ordering reduces search and keeps the objective independent of UI order.
        prepared.sort(key=lambda item: (len(item["candidates"]), -item["attention"]["points"],
                                        int(item["household"].get("id", 0))))
        shelter_ids = sorted({int(s["id"]) for s in shelters})
        shelter_index = {sid: idx for idx, sid in enumerate(shelter_ids)}
        remaining_tenths = []
        for sid in shelter_ids:
            shelter = next(s for s in shelters if int(s["id"]) == sid)
            remaining = max(0.0, float(shelter["capacity_units"]) - float(shelter.get("occupied_units", 0)))
            remaining_tenths.append(int(round(remaining * 10)))
        vehicle_ids = sorted(int(v["id"]) for v in vehicles if v.get("available"))
        vehicle_bit = {vid: 1 << idx for idx, vid in enumerate(vehicle_ids)}
        vehicle_by_id = {int(v["id"]): v for v in vehicles}
        max_exact = 14

        if len(prepared) <= max_exact and len(vehicle_ids) <= 20:
            @lru_cache(maxsize=None)
            def solve(index: int, remaining: tuple[int, ...], available_mask: int):
                if index >= len(prepared):
                    return (0, 0, 0.0, tuple())
                item = prepared[index]
                household = item["household"]
                attention_points = int(item["attention"]["points"])
                # Option to leave this household for human/manual coordination.
                child = solve(index + 1, remaining, available_mask)
                best = (child[0], child[1], child[2], ((None, None, None),) + child[3])
                units10 = int(round(animal_units(household.get("animals", {})) * 10))
                for candidate in item["candidates"]:
                    si = shelter_index[candidate["shelter_id"]]
                    bit = vehicle_bit.get(candidate["vehicle_id"], 0)
                    if not bit or not (available_mask & bit) or remaining[si] < units10:
                        continue
                    new_remaining = list(remaining)
                    new_remaining[si] -= units10
                    child = solve(index + 1, tuple(new_remaining), available_mask ^ bit)
                    result = (
                        child[0] + 1, child[1] + attention_points,
                        child[2] + candidate["quality_score"],
                        ((candidate["shelter_id"], candidate["vehicle_id"], candidate),) + child[3],
                    )
                    if self._better(result, best):
                        best = result
                return best

            solution = solve(0, tuple(remaining_tenths), sum(vehicle_bit.values()))
            selected = solution[3]
            algorithm = "Exact constrained search"
            states = solve.cache_info().currsize
        else:
            # Predictable bounded-time fallback for unusually large batches.
            remaining = list(remaining_tenths)
            free_mask = sum(vehicle_bit.values())
            selected = []
            for item in prepared:
                household = item["household"]
                units10 = int(round(animal_units(household.get("animals", {})) * 10))
                feasible = []
                for candidate in item["candidates"]:
                    si = shelter_index[candidate["shelter_id"]]
                    bit = vehicle_bit.get(candidate["vehicle_id"], 0)
                    if bit and (free_mask & bit) and remaining[si] >= units10:
                        feasible.append(candidate)
                feasible.sort(key=lambda c: (-c["quality_score"], c["shelter_id"], c["vehicle_id"]))
                if feasible:
                    choice = feasible[0]
                    selected.append((choice["shelter_id"], choice["vehicle_id"], choice))
                    remaining[shelter_index[choice["shelter_id"]]] -= units10
                    free_mask ^= vehicle_bit[choice["vehicle_id"]]
                else:
                    selected.append((None, None, None))
            algorithm = "Bounded-time priority heuristic"
            states = None

        assignments = []
        for item, choice in zip(prepared, selected):
            household = item["household"]
            if not choice or choice[0] is None:
                if not any(u["household_id"] == household.get("id") for u in unallocated):
                    reason = "No globally feasible combination remains after accounting for shared shelter capacity and one-vehicle-per-household constraints."
                    unallocated.append({
                        "household_id": household.get("id"), "owner_name": household.get("owner_name", "Unknown"),
                        "village": household.get("village", ""), "reason": reason,
                        "care_attention": item["attention"],
                    })
                continue
            _, _, candidate = choice
            assignments.append({
                "household_id": household.get("id"), "owner_name": household.get("owner_name", "Unknown"),
                "village": household.get("village", ""), "animal_units": candidate["animal_units"],
                "care_attention": item["attention"], "shelter_id": candidate["shelter_id"],
                "shelter_name": candidate["shelter_name"], "shelter_village": candidate["shelter_village"],
                "vehicle_id": candidate["vehicle_id"], "vehicle_name": candidate["vehicle_name"],
                "shelter_score": candidate["shelter_score"], "vehicle_fit_score": candidate["vehicle_fit_score"],
                "quality_score": candidate["quality_score"], "distance_km_approx": candidate["distance_km_approx"],
                "reasons": candidate["reasons"],
            })

        # Return deterministic UI ordering by household ID, not internal search order.
        assignments.sort(key=lambda row: int(row.get("household_id") or 0))
        unallocated.sort(key=lambda row: int(row.get("household_id") or 0))
        return {
            "agent": self.name, "algorithm": algorithm, "search_states": states,
            "objective": "Maximize households served, then care-attention points, then match quality.",
            "assignments": assignments, "unallocated": unallocated,
            "summary": {
                "households_considered": len(households), "proposed": len(assignments),
                "unallocated": len(unallocated),
                "care_attention_cases_served": sum(1 for a in assignments if a["care_attention"]["points"] > 0),
                "total_animal_units_allocated": round(sum(a["animal_units"] for a in assignments), 2),
                "average_match_quality": round(sum(a["quality_score"] for a in assignments) / len(assignments), 3) if assignments else 0.0,
            },
            "human_approval_required": True,
            "simulation_only": True,
            "generated_at": now_iso(),
        }


class Orchestrator:
    """Sequential, auditable multi-agent workflow; all allocation proposals require human approval."""
    def __init__(self):
        self.alert_agent = AlertAgent()
        self.inventory_agent = AnimalInventoryAgent()
        self.match_agent = ShelterMatchingAgent()
        self.logistics_agent = LogisticsAgent()
        self.recovery_agent = RecoveryAgent()
        self.resource_agent = ResourceAllocationAgent()

    def run(self, alert_text: str, severity: str, household: dict[str, Any],
            shelters: list[dict[str, Any]], vehicles: list[dict[str, Any]]) -> dict[str, Any]:
        alert = self.alert_agent.run(alert_text, severity)
        inventory = {
            "agent": "Animal Inventory Agent", "animals": household["animals"],
            "animal_units": animal_units(household["animals"]), "method": "Structured household record",
            "human_confirmation_required": True,
        }
        matches = self.match_agent.run(household, shelters)
        logistics = self.logistics_agent.run(household, matches, vehicles)
        recovery = self.recovery_agent.run(household)
        return {
            "alert": alert, "inventory": inventory,
            "matching": [{"shelter": m["shelter"], "score": m["score"],
                          "distance_km_approx": m["distance_km_approx"], "reasons": m["reasons"]} for m in matches],
            "logistics": logistics, "recovery": recovery,
            "human_approval_required": True,
            "workflow_status": "awaiting_dispatcher_review" if logistics["status"] == "proposed" else "manual_review_required",
            "generated_at": now_iso(),
        }
