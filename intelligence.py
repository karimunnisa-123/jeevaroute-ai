"""Official alert intake and animal-inclusive preparedness intelligence.

This module deliberately separates source ingestion from operational decisions:
- NDMA SACHET RSS items are fetched on-demand and displayed with provenance.
- The PreparednessAgent produces generic checklists and data-quality gaps.
- Nothing here authorizes evacuation, certifies shelter safety, or generates road routes.
"""
from __future__ import annotations

import email.utils
import html
import json
import os
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any

from agents import animal_units, requires_veterinary_support

SACHET_FEED_URL = "https://sachet.ndma.gov.in/cap_public_website/rss/rss_india.xml"
SACHET_SOURCE_NAME = "NDMA SACHET — India CAP RSS"
MAX_FEED_BYTES = 1_500_000
CACHE_SECONDS = 120
_feed_cache: dict[str, Any] = {"fetched_at": 0.0, "items": None, "error": None}


class AlertFeedError(RuntimeError):
    pass


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        cleaned = data.strip()
        if cleaned:
            self.parts.append(cleaned)


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    parser = _TextExtractor()
    try:
        parser.feed(html.unescape(value))
        result = " ".join(parser.parts)
    except Exception:
        result = re.sub(r"<[^>]+>", " ", html.unescape(value))
    return re.sub(r"\s+", " ", result).strip()


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1].casefold()


def _first_text(element: ET.Element, names: set[str]) -> str:
    for child in element.iter():
        if _local_name(child.tag) in names:
            value = clean_text(" ".join(child.itertext()))
            if value:
                return value
    return ""


def _parse_date(value: str) -> str | None:
    if not value:
        return None
    try:
        dt = email.utils.parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat(timespec="seconds")
    except (TypeError, ValueError, OverflowError):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).isoformat(timespec="seconds")
        except (TypeError, ValueError, OverflowError):
            return None


def _safe_http_url(value: str) -> str | None:
    value = (value or "").strip()
    return value if value.startswith(("https://", "http://")) else None


def _severity(value: str) -> str:
    val = (value or "").casefold()
    if any(x in val for x in ("extreme", "severe", "red", "emergency")):
        return "Severe"
    if any(x in val for x in ("moderate", "warning", "orange")):
        return "Moderate"
    if any(x in val for x in ("minor", "watch", "yellow")):
        return "Minor"
    return "Unspecified"


def parse_sachet_xml(xml_bytes: bytes, query: str = "", limit: int = 40) -> list[dict[str, Any]]:
    """Parse standard RSS or Atom and CAP-enriched elements from SACHET output."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise AlertFeedError("The official alert feed returned malformed XML.") from exc

    entries = [node for node in root.iter() if _local_name(node.tag) in {"item", "entry"}]
    results: list[dict[str, Any]] = []
    needle = (query or "").casefold().strip()
    for entry in entries:
        title = _first_text(entry, {"headline", "title", "event"}) or "Untitled official alert"
        description = _first_text(entry, {"description", "summary", "content", "instruction"})
        event = _first_text(entry, {"event"})
        area = _first_text(entry, {"areadesc", "area", "geocode"})
        severity_raw = _first_text(entry, {"severity"})
        urgency = _first_text(entry, {"urgency"})
        certainty = _first_text(entry, {"certainty"})
        published_raw = _first_text(entry, {"pubdate", "published", "updated", "effective", "sent"})
        link = _first_text(entry, {"link"})
        if not link:
            for child in entry.iter():
                if _local_name(child.tag) == "link":
                    link = child.attrib.get("href", "")
                    if link:
                        break
        guid = _first_text(entry, {"guid", "id"})
        searchable = " ".join((title, description, event, area)).casefold()
        if needle and needle not in searchable:
            continue
        published = _parse_date(published_raw)
        results.append({
            "id": guid or link or f"alert-{len(results)+1}",
            "title": title[:500],
            "event": event[:200],
            "description": description[:3000],
            "area": area[:500],
            "severity": _severity(severity_raw),
            "severity_raw": severity_raw or "Not supplied in parsed feed fields",
            "urgency": urgency,
            "certainty": certainty,
            "published": published,
            "published_raw": published_raw,
            "link": _safe_http_url(link) or _safe_http_url(guid),
            "source": SACHET_SOURCE_NAME,
        })
        if len(results) >= max(1, min(int(limit), 100)):
            break
    return results


def fetch_sachet_alerts(query: str = "", limit: int = 40, force_refresh: bool = False) -> dict[str, Any]:
    """Fetch NDMA SACHET's all-India CAP RSS on demand, with a short process cache."""
    now = time.monotonic()
    if (not force_refresh and _feed_cache.get("items") is not None
            and now - float(_feed_cache.get("fetched_at", 0)) < CACHE_SECONDS):
        items = list(_feed_cache["items"])
        fetched_at = _feed_cache.get("fetched_iso")
    else:
        req = urllib.request.Request(
            SACHET_FEED_URL,
            headers={"User-Agent": "JeevaRouteAI-HackathonPrototype/1.0", "Accept": "application/rss+xml, application/xml, text/xml"},
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as response:
                raw = response.read(MAX_FEED_BYTES + 1)
            if len(raw) > MAX_FEED_BYTES:
                raise AlertFeedError("The official alert feed exceeded the prototype's size limit.")
            items = parse_sachet_xml(raw, query="", limit=100)
            fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
            _feed_cache.update({"fetched_at": now, "fetched_iso": fetched_at, "items": items, "error": None})
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            _feed_cache["error"] = type(exc).__name__
            raise AlertFeedError(
                "Could not reach NDMA SACHET right now. Check your internet connection and try again, "
                "or open the official SACHET portal directly. No live alert data has been assumed."
            ) from exc
    needle = (query or "").casefold().strip()
    if needle:
        items = [item for item in items if needle in " ".join(
            str(item.get(k, "")) for k in ("title", "description", "event", "area")
        ).casefold()]
    items = items[:max(1, min(int(limit), 100))]
    return {
        "source": SACHET_SOURCE_NAME,
        "source_url": SACHET_FEED_URL,
        "portal_url": "https://sachet.ndma.gov.in/",
        "fetched_at": fetched_at,
        "cache_seconds": CACHE_SECONDS,
        "total_returned": len(items),
        "query": query,
        "items": items,
        "notice": (
            "These are source alerts, not livestock-specific evacuation orders. Open the original bulletin "
            "and follow the district / SDMA instructions. The app does not automatically dispatch people or animals."
        ),
    }


TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "title": "Animal-inclusive preparedness checklist",
        "follow": "Follow current district / State Disaster Management Authority instructions. Do not rely on this app as an emergency authority.",
        "contact": "Confirm the local control-room number, veterinary officer and designated animal-response contact before an incident.",
        "inventory": "Verify each household's animal counts, owner contact, consent and current location. Mark uncertain records for human review.",
        "care": "List medicines, injuries, mobility needs and veterinary instructions; coordinate specific care with a qualified veterinary professional.",
        "supplies": "Ask the authorized shelter coordinator to confirm water, fodder, species separation and usable capacity before referring animals.",
        "transport": "Confirm vehicle suitability, handler availability and owner consent with the response coordinator. Capacity figures in this demo are illustrative.",
        "identity": "Prepare owner contact details and animal identification / ownership records for later reunification.",
        "flood": "Do not enter floodwater or move animals through flowing water. Use only routes and destinations confirmed by authorized responders.",
        "cyclone": "Secure essential animal records and supplies only when safe to do so. Follow official evacuation timing and responder instructions.",
        "heat": "Ask local veterinary staff about shade, ventilation and water arrangements appropriate to the animals and current conditions.",
        "fire": "Do not move animals toward smoke or fire. Follow the official evacuation zone and responder-approved destination.",
        "review": "Human review required",
        "disclaimer": "General planning prompts only. Not a medical assessment, evacuation order, shelter certification or safe-route recommendation.",
    },
    "te": {
        "title": "జంతువులతో కూడిన ముందస్తు సిద్ధత తనిఖీ జాబితా",
        "follow": "జిల్లా / రాష్ట్ర విపత్తు నిర్వహణ సంస్థ సూచనలను తప్పనిసరిగా పాటించండి. ఈ యాప్‌ను అత్యవసర అధికారిక వనరుగా పరిగణించవద్దు.",
        "contact": "స్థానిక కంట్రోల్ రూమ్, పశువైద్య అధికారి మరియు జంతు సహాయ సంప్రదింపు వివరాలను ముందుగానే నిర్ధారించండి.",
        "inventory": "ప్రతి కుటుంబం జంతువుల సంఖ్య, యజమాని సంప్రదింపు, సమ్మతి మరియు ప్రస్తుత స్థానాన్ని నిర్ధారించండి. సందేహాస్పద వివరాలను మానవ సమీక్షకు పంపండి.",
        "care": "మందులు, గాయాలు, కదలిక సమస్యలు మరియు పశువైద్య సూచనలను నమోదు చేసి, ప్రత్యేక సంరక్షణను అర్హత కలిగిన పశువైద్యునితో సమన్వయం చేయండి.",
        "supplies": "జంతువులను పంపే ముందు నీరు, మేత, జాతుల వేర్పాటు మరియు ఉపయోగించగల సామర్థ్యాన్ని అధికారిక ఆశ్రయ సమన్వయకర్తతో నిర్ధారించండి.",
        "transport": "వాహన అనుకూలత, నిర్వాహకుల లభ్యత మరియు యజమాని సమ్మతిని సమన్వయకర్తతో నిర్ధారించండి. ఈ డెమోలో సామర్థ్య సంఖ్యలు ఉదాహరణ మాత్రమే.",
        "identity": "తిరిగి యజమానికి అప్పగించేందుకు యజమాని వివరాలు మరియు జంతువుల గుర్తింపు / యాజమాన్య పత్రాలను సిద్ధం చేయండి.",
        "flood": "వరద నీటిలోకి వెళ్లవద్దు; ప్రవహించే నీటిలో జంతువులను తరలించవద్దు. అధికారుల నిర్ధారించిన మార్గాలు, గమ్యస్థానాలనే ఉపయోగించండి.",
        "cyclone": "సురక్షితంగా ఉన్నప్పుడే అవసరమైన జంతు పత్రాలు, సరఫరాలను సిద్ధం చేయండి. అధికారిక తరలింపు సమయం మరియు సూచనలను పాటించండి.",
        "heat": "ప్రస్తుత పరిస్థితులకు సరిపోయే నీరు, నీడ, గాలి ప్రసరణ ఏర్పాట్ల గురించి స్థానిక పశువైద్య సిబ్బందిని సంప్రదించండి.",
        "fire": "పొగ లేదా అగ్ని వైపు జంతువులను తరలించవద్దు. అధికారిక తరలింపు ప్రాంతం, స్పందన సిబ్బంది నిర్ధారించిన గమ్యాన్ని అనుసరించండి.",
        "review": "మానవ సమీక్ష అవసరం",
        "disclaimer": "ఇవి సాధారణ ప్రణాళిక సూచనలు మాత్రమే. వైద్య అంచనా, తరలింపు ఆదేశం, ఆశ్రయ ధృవీకరణ లేదా సురక్షిత మార్గ సూచన కాదు.",
    },
    "hi": {
        "title": "पशुओं सहित आपदा-तैयारी जाँच सूची",
        "follow": "जिला / राज्य आपदा प्रबंधन प्राधिकरण के वर्तमान निर्देशों का पालन करें। इस ऐप को आपातकालीन प्राधिकरण न मानें।",
        "contact": "स्थानीय नियंत्रण कक्ष, पशु-चिकित्सक और पशु-राहत संपर्क की जानकारी पहले से सत्यापित करें।",
        "inventory": "हर परिवार के पशुओं की संख्या, मालिक का संपर्क, सहमति और वर्तमान स्थान की पुष्टि करें। अनिश्चित रिकॉर्ड मानव समीक्षा के लिए रखें।",
        "care": "दवाइयों, चोट, चलने-फिरने की जरूरत और पशु-चिकित्सकीय निर्देशों को दर्ज करें; विशेष देखभाल के लिए योग्य पशु-चिकित्सक से समन्वय करें।",
        "supplies": "पशुओं को भेजने से पहले अधिकृत आश्रय समन्वयक से पानी, चारा, प्रजाति-पृथक्करण और उपलब्ध क्षमता की पुष्टि करें।",
        "transport": "वाहन की उपयुक्तता, संचालक की उपलब्धता और मालिक की सहमति समन्वयक से सत्यापित करें। इस डेमो की क्षमता संख्याएँ केवल उदाहरण हैं।",
        "identity": "पुनर्मिलन के लिए मालिक का संपर्क और पशुओं की पहचान / स्वामित्व संबंधी रिकॉर्ड तैयार रखें।",
        "flood": "बाढ़ के पानी में प्रवेश न करें और बहते पानी से पशुओं को न ले जाएँ। केवल अधिकृत कर्मियों द्वारा पुष्टि किए गए मार्ग और स्थान अपनाएँ।",
        "cyclone": "केवल सुरक्षित होने पर पशुओं के जरूरी रिकॉर्ड और सामग्री तैयार करें। आधिकारिक निकासी समय और निर्देशों का पालन करें।",
        "heat": "मौजूदा परिस्थितियों के अनुसार छाया, हवा और पानी की व्यवस्था के लिए स्थानीय पशु-चिकित्सा कर्मियों से सलाह लें।",
        "fire": "पशुओं को धुएँ या आग की ओर न ले जाएँ। आधिकारिक निकासी क्षेत्र और आपदा कर्मियों द्वारा स्वीकृत स्थान का पालन करें।",
        "review": "मानवीय समीक्षा आवश्यक",
        "disclaimer": "ये केवल सामान्य योजना-सुझाव हैं। यह चिकित्सकीय आकलन, निकासी आदेश, आश्रय प्रमाणन या सुरक्षित मार्ग की सलाह नहीं है।",
    },
}


class PreparednessAgent:
    """Creates auditable, rule-based readiness summaries; never issues dispatch decisions."""
    name = "Preparedness Agent"

    def run(
        self,
        households: list[dict[str, Any]],
        shelters: list[dict[str, Any]],
        vehicles: list[dict[str, Any]],
        alert_text: str = "",
        severity: str = "Watch",
        source: str = "manual_demo",
        language: str = "en",
    ) -> dict[str, Any]:
        lang = language if language in TRANSLATIONS else "en"
        tr = TRANSLATIONS[lang]
        text = (alert_text or "").casefold()
        hazard = "flood" if any(k in text for k in ("flood", "inundation", "వర్షపు నీరు", "వరద", "बाढ़")) else \
                 "cyclone" if any(k in text for k in ("cyclone", "storm", "wind", "తుఫాను", "చండమಾರುతం", "चक्रवात", "तूफान")) else \
                 "heat" if any(k in text for k in ("heat", "hot", "heatwave", "వేడి", "ఎండ", "गर्मी", "लू")) else \
                 "fire" if any(k in text for k in ("fire", "wildfire", "smoke", "అగ్ని", "మంట", "आग", "धुआँ")) else "general"

        animal_counts: dict[str, int] = {}
        for household in households:
            for species, count in (household.get("animals") or {}).items():
                animal_counts[species] = animal_counts.get(species, 0) + int(count)
        total_animals = sum(animal_counts.values())
        consent_missing = sum(1 for h in households if not h.get("owner_consent"))
        contact_missing = sum(1 for h in households if not str(h.get("contact", "")).strip())
        care_cases = [h for h in households if requires_veterinary_support(h.get("special_needs", ""))]
        complete = 0
        for h in households:
            complete += int(bool(h.get("owner_consent")))
            complete += int(bool(str(h.get("contact", "")).strip()))
            complete += int(bool(h.get("animals")))
            complete += int(h.get("lat") is not None and h.get("lon") is not None)
        record_fields = len(households) * 4
        record_completeness = round(100 * complete / record_fields) if record_fields else 0

        free_shelter_units = round(sum(max(0.0, float(s.get("capacity_units", 0)) - float(s.get("occupied_units", 0))) for s in shelters), 1)
        available_vehicle_units = round(sum(float(v.get("capacity_units", 0)) for v in vehicles if v.get("available")), 1)
        veterinary_shelters = sum(1 for s in shelters if s.get("vet_available"))
        water_shelters = sum(1 for s in shelters if s.get("water_available"))
        feed_shelters = sum(1 for s in shelters if s.get("feed_available"))
        care_gap = bool(care_cases) and veterinary_shelters == 0

        gaps: list[dict[str, str]] = []
        if consent_missing:
            gaps.append({"level": "high", "title": f"{consent_missing} household record(s) lack consent", "detail": "Do not include these records in proposed allocation until consent is verified."})
        if contact_missing:
            gaps.append({"level": "medium", "title": f"{contact_missing} household record(s) have no contact number", "detail": "Collect a verified emergency contact through an authorized, consent-based process."})
        if not water_shelters:
            gaps.append({"level": "high", "title": "No shelter lists water availability", "detail": "Confirm water arrangements with shelter operators before any referral."})
        if not feed_shelters:
            gaps.append({"level": "medium", "title": "No shelter lists feed availability", "detail": "Confirm suitable fodder / feed stocks and replenishment with local animal-husbandry staff."})
        if care_gap:
            gaps.append({"level": "high", "title": "Veterinary-support gap", "detail": "Some owner notes mention veterinary care, but no listed shelter advertises vet support. Seek authorized veterinary coordination."})
        if available_vehicle_units < animal_units({k: int(v) for k, v in animal_counts.items()}):
            gaps.append({"level": "medium", "title": "Listed vehicle capacity is below aggregate animal demand", "detail": "Prototype capacity units are illustrative; confirm real vehicles, species suitability, handlers and transport rules."})
        if not gaps:
            gaps.append({"level": "info", "title": "No data-quality gap detected by current rules", "detail": "This does not establish operational readiness or shelter safety. Verify all records and facilities with responsible people."})

        action_keys = ["follow", "contact", "inventory", "care", "supplies", "transport", "identity"]
        hazard_key = {"flood": "flood", "cyclone": "cyclone", "heat": "heat", "fire": "fire"}.get(hazard)
        if hazard_key:
            action_keys.insert(1, hazard_key)
        actions = [{"id": key, "text": tr[key], "priority": "high" if key in {"follow", "flood", "fire"} else "standard"} for key in action_keys]

        return {
            "agent": self.name,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": source,
            "source_label": SACHET_SOURCE_NAME if source == "ndma_sachet" else "Manual demonstration scenario",
            "alert_text": alert_text[:2000],
            "severity": severity,
            "hazard_category": {"flood": "Flood / inundation", "cyclone": "Cyclone / severe storm", "heat": "Heat stress", "fire": "Fire / smoke", "general": "General / unclassified hazard"}[hazard],
            "language": lang,
            "title": tr["title"],
            "summary": {
                "households": len(households),
                "animals": total_animals,
                "animal_counts": animal_counts,
                "households_with_veterinary_notes": len(care_cases),
                "consent_missing": consent_missing,
                "contact_missing": contact_missing,
                "record_completeness_percent": record_completeness,
                "shelters_listed": len(shelters),
                "shelter_capacity_units_free_demo": free_shelter_units,
                "shelters_with_water_listed": water_shelters,
                "shelters_with_feed_listed": feed_shelters,
                "shelters_with_vet_listed": veterinary_shelters,
                "available_vehicles": sum(1 for v in vehicles if v.get("available")),
                "available_vehicle_capacity_units_demo": available_vehicle_units,
                "aggregate_animal_capacity_units_demo": animal_units({k: int(v) for k, v in animal_counts.items()}),
            },
            "gaps": gaps,
            "actions": actions,
            "disclaimer": tr["disclaimer"],
            "human_review_required": True,
            "simulation_only": True,
            "alert_source_official": source == "ndma_sachet",
        }
