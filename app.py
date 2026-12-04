from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from agents import Orchestrator, animal_units, parse_inventory_rules
from intelligence import AlertFeedError, PreparednessAgent, fetch_sachet_alerts
from security import demo_reset_is_enabled, demo_reset_token_matches

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(exist_ok=True)
DB_PATH = Path(os.getenv("DATABASE_PATH", str(INSTANCE_DIR / "jeeva_route.db")))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "local-dev-only-change-before-deploy")
app.config["JSON_SORT_KEYS"] = False
orchestrator = Orchestrator()
preparedness_agent = PreparednessAgent()


@contextmanager
def db() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def row_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    item = dict(row)
    for field in ("animals", "species_supported"):
        if field in item and isinstance(item[field], str):
            item[field] = json.loads(item[field])
    for field in ("water_available", "feed_available", "vet_available", "available", "owner_consent"):
        if field in item:
            item[field] = bool(item[field])
    return item


def init_db() -> None:
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS households (
            id INTEGER PRIMARY KEY AUTOINCREMENT, owner_name TEXT NOT NULL,
            village TEXT NOT NULL, contact TEXT DEFAULT '', lat REAL NOT NULL, lon REAL NOT NULL,
            animals TEXT NOT NULL, special_needs TEXT DEFAULT '', owner_consent INTEGER DEFAULT 0,
            status TEXT DEFAULT 'registered', created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS shelters (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, village TEXT NOT NULL,
            lat REAL NOT NULL, lon REAL NOT NULL, capacity_units REAL NOT NULL,
            occupied_units REAL DEFAULT 0, species_supported TEXT NOT NULL,
            water_available INTEGER DEFAULT 0, feed_available INTEGER DEFAULT 0,
            vet_available INTEGER DEFAULT 0, contact TEXT DEFAULT '',
            simulated INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, driver TEXT DEFAULT '',
            capacity_units REAL NOT NULL, available INTEGER DEFAULT 1, contact TEXT DEFAULT '',
            simulated INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, household_id INTEGER NOT NULL,
            shelter_id INTEGER NOT NULL, vehicle_id INTEGER NOT NULL, status TEXT DEFAULT 'proposed',
            plan_json TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(household_id) REFERENCES households(id),
            FOREIGN KEY(shelter_id) REFERENCES shelters(id),
            FOREIGN KEY(vehicle_id) REFERENCES vehicles(id)
        );
        CREATE TABLE IF NOT EXISTS agent_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, household_id INTEGER,
            agent_name TEXT NOT NULL, message TEXT NOT NULL, level TEXT DEFAULT 'info',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL
        );
        """)
        if conn.execute("SELECT COUNT(*) FROM households").fetchone()[0] == 0:
            seed_demo(conn)


def seed_demo(conn: sqlite3.Connection) -> None:
    # Fictional coordinates, shelter names, owners, vehicles and capacities for UI demonstration only.
    households = [
        ("Ramu Naidu", "Demo Hamlet A", "9000000001", 16.62, 82.18,
         {"cow": 3, "goat": 2}, "One cow needs routine medication", 1),
        ("Lakshmi Devi", "Demo Hamlet B", "9000000002", 16.66, 82.22,
         {"goat": 5, "chicken": 8}, "Keep poultry in covered crates", 1),
        ("Ravi Kumar", "Demo Hamlet C", "9000000003", 16.58, 82.25,
         {"buffalo": 2}, "Large-animal handling support required", 1),
        ("Saira Begum", "Demo Hamlet A", "9000000004", 16.64, 82.16,
         {"cow": 1, "goat": 4}, "Owner requests to travel with animals if possible", 1),
        ("Sita Rao", "Demo Hamlet D", "9000000005", 16.69, 82.14,
         {"chicken": 10, "goat": 1}, "Poultry boxes needed", 1),
    ]
    conn.executemany("""INSERT INTO households
        (owner_name,village,contact,lat,lon,animals,special_needs,owner_consent)
        VALUES (?,?,?,?,?,?,?,?)""",
        [(a,b,c,d,e,json.dumps(f),g,h) for a,b,c,d,e,f,g,h in households])
    shelters = [
        ("Coastal Care Yard", "Demo Village North", 16.70, 82.20, 30, 4,
         ["cow","goat","chicken","calf","dog","sheep"], 1,1,1,"Demo coordinator 1"),
        ("Community Fodder Point", "Demo Village East", 16.61, 82.30, 24, 6,
         ["cow","buffalo","goat","sheep","calf"], 1,1,0,"Demo coordinator 2"),
        ("Poultry & Small Stock Hub", "Demo Village South", 16.54, 82.19, 18, 2,
         ["goat","chicken","dog","sheep"], 1,0,1,"Demo coordinator 3"),
    ]
    conn.executemany("""INSERT INTO shelters
        (name,village,lat,lon,capacity_units,occupied_units,species_supported,water_available,feed_available,vet_available,contact)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        [(a,b,c,d,e,f,json.dumps(g),h,i,j,k) for a,b,c,d,e,f,g,h,i,j,k in shelters])
    vehicles = [
        ("Livestock Carrier 01", "Demo Driver A", 14, 1, "Demo dispatch 01"),
        ("Animal Transport 02", "Demo Driver B", 8, 1, "Demo dispatch 02"),
        ("Small Stock Van 03", "Demo Driver C", 5, 1, "Demo dispatch 03"),
    ]
    conn.executemany("INSERT INTO vehicles (name,driver,capacity_units,available,contact) VALUES (?,?,?,?,?)", vehicles)
    conn.execute("INSERT OR REPLACE INTO settings (key,value) VALUES ('alert_text',?)",
                 ("SIMULATED SCENARIO: District control room has issued a mock cyclone preparedness notice for the coastal demo area. Verify all actual alerts with official authorities.",))
    conn.execute("INSERT OR REPLACE INTO settings (key,value) VALUES ('alert_severity','Watch')")


def get_households(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return [row_dict(r) for r in conn.execute("SELECT * FROM households ORDER BY id DESC")]


def get_shelters(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return [row_dict(r) for r in conn.execute("SELECT * FROM shelters ORDER BY id")]


def get_vehicles(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return [row_dict(r) for r in conn.execute("SELECT * FROM vehicles ORDER BY id")]


def add_log(conn: sqlite3.Connection, household_id: int | None, agent: str, message: str, level: str = "info") -> None:
    conn.execute("INSERT INTO agent_logs (household_id,agent_name,message,level) VALUES (?,?,?,?)",
                 (household_id, agent, message, level))


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/dashboard")
def dashboard():
    with db() as conn:
        households = get_households(conn)
        shelters = get_shelters(conn)
        vehicles = get_vehicles(conn)
        assignments = [dict(r) for r in conn.execute("""SELECT a.*, h.owner_name, h.village,
            s.name AS shelter_name, v.name AS vehicle_name FROM assignments a
            JOIN households h ON h.id=a.household_id JOIN shelters s ON s.id=a.shelter_id
            JOIN vehicles v ON v.id=a.vehicle_id ORDER BY a.id DESC""")]
        logs = [dict(r) for r in conn.execute("SELECT * FROM agent_logs ORDER BY id DESC LIMIT 12")]
        alert = {r["key"]: r["value"] for r in conn.execute("SELECT * FROM settings")}
    return jsonify({"households": households, "shelters": shelters, "vehicles": vehicles,
                    "assignments": assignments, "logs": logs, "alert": alert,
                    "simulation": True,
                    "stats": {
                        "households": len(households),
                        "animals": sum(sum(h["animals"].values()) for h in households),
                        "shelters": len(shelters),
                        "available_vehicles": sum(v["available"] for v in vehicles),
                        "proposed": sum(a["status"] == "proposed" for a in assignments),
                        "in_transit": sum(a["status"] == "in_transit" for a in assignments),
                        "arrived": sum(a["status"] == "arrived" for a in assignments),
                    }})


@app.post("/api/households")
def create_household():
    data = request.get_json(silent=True) or {}
    owner = str(data.get("owner_name", "")).strip()
    village = str(data.get("village", "")).strip()
    animals = data.get("animals")
    inventory_method = "Manual count fields"
    if not isinstance(animals, dict):
        animals = {}
    try:
        animals = {str(k).lower(): int(v) for k,v in animals.items()
                   if str(k).lower() in {"cow","buffalo","goat","sheep","chicken","calf","dog"} and int(v) > 0}
        if not animals and str(data.get("animal_message", "")).strip():
            extracted = orchestrator.inventory_agent.run(str(data.get("animal_message", "")))
            animals = extracted["animals"]
            inventory_method = extracted["method"]
        lat, lon = float(data.get("lat")), float(data.get("lon"))
    except (TypeError, ValueError):
        return jsonify({"error": "Enter valid coordinates and whole-number animal counts."}), 400
    if not owner or not village or not animals or animal_units(animals) <= 0:
        return jsonify({"error": "Owner, village and at least one animal count are required."}), 400
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return jsonify({"error": "Coordinates are outside valid latitude/longitude ranges."}), 400
    with db() as conn:
        cur = conn.execute("""INSERT INTO households
          (owner_name,village,contact,lat,lon,animals,special_needs,owner_consent)
          VALUES (?,?,?,?,?,?,?,?)""",
          (owner, village, str(data.get("contact", "")), lat, lon, json.dumps(animals),
           str(data.get("special_needs", "")), int(bool(data.get("owner_consent", False)))))
        hid = cur.lastrowid
        add_log(conn, hid, "Animal Inventory Agent", f"Registered {sum(animals.values())} animals for {owner} using {inventory_method}. Owner confirmation required.")
        created = row_dict(conn.execute("SELECT * FROM households WHERE id=?", (hid,)).fetchone())
    return jsonify({"household": created}), 201


def optimization_snapshot(conn: sqlite3.Connection) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Build a non-mutating snapshot that treats pending proposals as re-optimizable.

    Already approved / in-transit / arrived cases remain locked and keep their
    current resource reservations. Pending proposals are temporarily released
    in this in-memory snapshot so they can be compared as one global batch.
    """
    households = get_households(conn)
    shelters = get_shelters(conn)
    vehicles = get_vehicles(conn)
    household_by_id = {h["id"]: h for h in households}
    shelter_by_id = {s["id"]: s for s in shelters}
    vehicle_by_id = {v["id"]: v for v in vehicles}
    pending = conn.execute("SELECT * FROM assignments WHERE status='proposed'").fetchall()
    for assignment in pending:
        household = household_by_id.get(assignment["household_id"])
        shelter = shelter_by_id.get(assignment["shelter_id"])
        vehicle = vehicle_by_id.get(assignment["vehicle_id"])
        if household and shelter:
            units = animal_units(household["animals"])
            shelter["occupied_units"] = max(0.0, float(shelter["occupied_units"]) - units)
        if vehicle:
            vehicle["available"] = True
    # Proposed cases can be reconsidered. Cases already through human approval
    # or physically in the recovery workflow are deliberately not reallocated.
    candidates = [h for h in households if h.get("status") in {"registered", "proposal_pending"}]
    return candidates, shelters, vehicles


def apply_optimized_plan(conn: sqlite3.Connection) -> dict[str, Any]:
    """Cancel only unapproved proposals, then persist a globally optimized batch."""
    previous = conn.execute("SELECT * FROM assignments WHERE status='proposed'").fetchall()
    household_by_id = {h["id"]: h for h in get_households(conn)}
    for assignment in previous:
        household = household_by_id.get(assignment["household_id"])
        if household:
            units = animal_units(household["animals"])
            conn.execute("UPDATE shelters SET occupied_units=MAX(0,occupied_units-?) WHERE id=?",
                         (units, assignment["shelter_id"]))
            conn.execute("UPDATE households SET status='registered' WHERE id=?", (assignment["household_id"],))
        conn.execute("UPDATE vehicles SET available=1 WHERE id=?", (assignment["vehicle_id"],))
        conn.execute("UPDATE assignments SET status='cancelled' WHERE id=?", (assignment["id"],))
        add_log(conn, assignment["household_id"], "Resource Allocation Agent",
                f"Pending proposal {assignment['id']} released for global re-optimization; no dispatch had been approved.")

    households, shelters, vehicles = optimization_snapshot(conn)
    result = orchestrator.resource_agent.run(households, shelters, vehicles)
    result["alert"] = {r["key"]: r["value"] for r in conn.execute("SELECT * FROM settings")}
    result["created_assignment_ids"] = []
    household_lookup = {h["id"]: h for h in households}
    for allocation in result["assignments"]:
        household = household_lookup.get(allocation["household_id"])
        if not household:
            continue
        plan = {
            "workflow_status": "awaiting_dispatcher_review",
            "human_approval_required": True,
            "simulation_only": True,
            "allocation": allocation,
            "matching": [{
                "shelter": {"id": allocation["shelter_id"], "name": allocation["shelter_name"]},
                "score": allocation["shelter_score"],
                "distance_km_approx": allocation["distance_km_approx"],
                "reasons": allocation["reasons"],
            }],
            "logistics": {
                "agent": "Logistics Agent", "status": "proposed",
                "shelter_id": allocation["shelter_id"], "vehicle_id": allocation["vehicle_id"],
                "matching_score": allocation["quality_score"],
                "caveat": "Simulation allocation only. Straight-line demo distance is not a road route. Verify shelter acceptance, vehicle suitability, route safety and official instructions with authorized responders.",
            },
            "recovery": orchestrator.recovery_agent.run(household),
            "alert": orchestrator.alert_agent.run(
                result["alert"].get("alert_text", ""), result["alert"].get("alert_severity", "Watch")
            ),
            "resource_allocation": {
                "algorithm": result["algorithm"], "objective": result["objective"],
                "care_attention": allocation["care_attention"],
            },
        }
        cur = conn.execute("""INSERT INTO assignments (household_id,shelter_id,vehicle_id,status,plan_json)
            VALUES (?,?,?,'proposed',?)""",
            (allocation["household_id"], allocation["shelter_id"], allocation["vehicle_id"], json.dumps(plan)))
        assignment_id = cur.lastrowid
        result["created_assignment_ids"].append(assignment_id)
        conn.execute("UPDATE shelters SET occupied_units=occupied_units+? WHERE id=?",
                     (allocation["animal_units"], allocation["shelter_id"]))
        conn.execute("UPDATE vehicles SET available=0 WHERE id=?", (allocation["vehicle_id"],))
        conn.execute("UPDATE households SET status='proposal_pending' WHERE id=?", (allocation["household_id"],))
        add_log(conn, allocation["household_id"], "Alert Agent",
                "Scenario context attached; source remains manual / simulated, not verified against an official feed.")
        add_log(conn, allocation["household_id"], "Animal Inventory Agent",
                f"Used confirmed household record: {household['animals']}. Owner confirmation remains required.")
        add_log(conn, allocation["household_id"], "Shelter Matching Agent",
                f"Selected {allocation['shelter_name']} with score {allocation['shelter_score']:.3f}; alternatives were compared.")
        add_log(conn, allocation["household_id"], "Logistics Agent",
                f"Paired {allocation['vehicle_name']} with {allocation['shelter_name']} under shared capacity constraints.")
        add_log(conn, allocation["household_id"], "Recovery Agent",
                "Generated owner-consent, care, arrival and reunification checklist.")
        add_log(conn, allocation["household_id"], "Resource Allocation Agent",
                f"Global optimizer selected {allocation['shelter_name']} + {allocation['vehicle_name']}; {allocation['care_attention']['label'].lower()}.")

    result["summary"]["proposed"] = len(result["created_assignment_ids"])
    result["created"] = len(result["created_assignment_ids"])
    result["manual_review"] = len(result["unallocated"])
    result["cancelled_pending_proposals"] = len(previous)
    return result


@app.post("/api/optimization-preview")
def optimization_preview():
    with db() as conn:
        households, shelters, vehicles = optimization_snapshot(conn)
        result = orchestrator.resource_agent.run(households, shelters, vehicles)
        add_log(conn, None, "Resource Allocation Agent",
                f"Non-mutating preview: {result['summary']['proposed']} feasible proposals, {result['summary']['unallocated']} cases held for review. No resources reserved.")
    return jsonify(result)


@app.post("/api/plan")
def plan():
    with db() as conn:
        result = apply_optimized_plan(conn)
    return jsonify(result)


@app.post("/api/optimization-apply")
def optimization_apply():
    with db() as conn:
        result = apply_optimized_plan(conn)
    return jsonify(result)


@app.post("/api/assignments/<int:assignment_id>/status")
def update_assignment(assignment_id: int):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    allowed = {"approved", "in_transit", "arrived", "reunified", "cancelled"}
    if status not in allowed:
        return jsonify({"error": f"Status must be one of: {', '.join(sorted(allowed))}."}), 400
    with db() as conn:
        assignment = conn.execute("SELECT * FROM assignments WHERE id=?", (assignment_id,)).fetchone()
        if not assignment:
            return jsonify({"error": "Assignment not found."}), 404
        old = assignment["status"]
        allowed_next = {
            "proposed": {"approved", "cancelled"},
            "approved": {"in_transit", "cancelled"},
            "in_transit": {"arrived"},
            "arrived": {"reunified"},
            "reunified": set(), "cancelled": set(),
        }
        if status not in allowed_next.get(old, set()):
            return jsonify({"error": f"Invalid transition: {old} → {status}. Follow the dispatch and recovery sequence."}), 409
        if status == "approved":
            owner = conn.execute("SELECT owner_consent FROM households WHERE id=?", (assignment["household_id"],)).fetchone()
            if not owner or not owner["owner_consent"]:
                return jsonify({"error": "Owner consent is not recorded. Confirm consent before approving dispatch."}), 409
        conn.execute("UPDATE assignments SET status=? WHERE id=?", (status, assignment_id))
        if status == "approved":
            conn.execute("UPDATE households SET status='approved_for_dispatch' WHERE id=?", (assignment["household_id"],))
        elif status == "in_transit":
            conn.execute("UPDATE households SET status='in_transit' WHERE id=?", (assignment["household_id"],))
        elif status == "arrived":
            conn.execute("UPDATE households SET status='at_shelter' WHERE id=?", (assignment["household_id"],))
            # Transport becomes available after confirmed arrival, not after the later reunification.
            conn.execute("UPDATE vehicles SET available=1 WHERE id=?", (assignment["vehicle_id"],))
        elif status == "reunified":
            conn.execute("UPDATE households SET status='reunified' WHERE id=?", (assignment["household_id"],))
            household = conn.execute("SELECT animals FROM households WHERE id=?", (assignment["household_id"],)).fetchone()
            units = animal_units(json.loads(household["animals"]))
            conn.execute("UPDATE shelters SET occupied_units=MAX(0,occupied_units-?) WHERE id=?", (units, assignment["shelter_id"]))
        elif status == "cancelled" and old != "cancelled":
            household = conn.execute("SELECT animals FROM households WHERE id=?", (assignment["household_id"],)).fetchone()
            units = animal_units(json.loads(household["animals"]))
            conn.execute("UPDATE shelters SET occupied_units=MAX(0,occupied_units-?) WHERE id=?", (units, assignment["shelter_id"]))
            conn.execute("UPDATE vehicles SET available=1 WHERE id=?", (assignment["vehicle_id"],))
            conn.execute("UPDATE households SET status='registered' WHERE id=?", (assignment["household_id"],))
        add_log(conn, assignment["household_id"], "Recovery Agent", f"Assignment {assignment_id} status changed: {old} → {status}.")
    return jsonify({"ok": True, "status": status})


@app.post("/api/alert")
def update_alert():
    data = request.get_json(silent=True) or {}
    text = str(data.get("alert_text", "")).strip()
    severity = str(data.get("severity", "Watch"))
    if not text:
        return jsonify({"error": "Alert description is required."}), 400
    with db() as conn:
        conn.execute("INSERT OR REPLACE INTO settings (key,value) VALUES ('alert_text',?)", (text,))
        conn.execute("INSERT OR REPLACE INTO settings (key,value) VALUES ('alert_severity',?)", (severity,))
        add_log(conn, None, "Alert Agent", "Manual / demo alert updated. Official warning status has not been verified.", "warning")
    return jsonify({"ok": True})



@app.get("/api/official-alerts")
def official_alerts():
    """Fetch the official NDMA SACHET all-India CAP RSS feed on demand.

    Query is a plain text filter over alert title, area and description; it does not
    change the underlying all-India source. No automatic dispatch is triggered.
    """
    query = str(request.args.get("q", "")).strip()[:100]
    try:
        result = fetch_sachet_alerts(query=query, limit=40, force_refresh=request.args.get("refresh") == "1")
    except AlertFeedError as exc:
        return jsonify({"error": str(exc), "source_url": "https://sachet.ndma.gov.in/"}), 502
    with db() as conn:
        add_log(conn, None, "Official Alert Intake Agent",
                f"Fetched NDMA SACHET RSS on demand; {result['total_returned']} item(s) shown. No dispatch action performed.")
    return jsonify(result)


@app.post("/api/preparedness")
def preparedness_preview():
    """Build a rules-based, human-reviewable animal-inclusive preparedness brief."""
    data = request.get_json(silent=True) or {}
    language = str(data.get("language", "en"))[:2].lower()
    source = str(data.get("source", "manual_demo"))
    if source not in {"manual_demo", "ndma_sachet"}:
        return jsonify({"error": "Unsupported preparedness source."}), 400
    if source == "ndma_sachet":
        alert_id = str(data.get("alert_id", "")).strip()[:500]
        if not alert_id:
            return jsonify({"error": "Select an alert from the fetched NDMA SACHET feed."}), 400
        try:
            feed = fetch_sachet_alerts(limit=100)
        except AlertFeedError as exc:
            return jsonify({"error": str(exc)}), 502
        selected = next((item for item in feed["items"] if item.get("id") == alert_id), None)
        if not selected:
            return jsonify({"error": "That alert is not in the currently fetched NDMA SACHET feed. Refresh the feed and select it again."}), 409
        alert_text = " — ".join(x for x in (selected.get("title"), selected.get("area"), selected.get("description")) if x)[:2000]
        severity = str(selected.get("severity", "Unspecified"))[:40]
    else:
        with db() as conn:
            settings = {r["key"]: r["value"] for r in conn.execute("SELECT * FROM settings")}
        alert_text = settings.get("alert_text", "")
        severity = settings.get("alert_severity", "Watch")
    with db() as conn:
        result = preparedness_agent.run(
            get_households(conn), get_shelters(conn), get_vehicles(conn),
            alert_text=alert_text, severity=severity, source=source, language=language,
        )
        add_log(conn, None, "Preparedness Agent",
                f"Generated {result['hazard_category']} readiness brief in {language.upper()}; human review required.")
    return jsonify(result)


@app.get("/api/field-map")
def field_map_data():
    """Return only the map fields needed by the interactive map page."""
    with db() as conn:
        households = get_households(conn)
        shelters = get_shelters(conn)
        assignments = [dict(r) for r in conn.execute("""SELECT a.id, a.household_id, a.shelter_id, a.vehicle_id, a.status,
            h.owner_name, h.village, h.lat AS household_lat, h.lon AS household_lon,
            s.name AS shelter_name, s.village AS shelter_village, s.lat AS shelter_lat, s.lon AS shelter_lon
            FROM assignments a JOIN households h ON h.id=a.household_id JOIN shelters s ON s.id=a.shelter_id
            WHERE a.status != 'cancelled' ORDER BY a.id DESC""")]
    return jsonify({"households": households, "shelters": shelters, "assignments": assignments,
                    "simulation_only": True,
                    "notice": "All seeded coordinates and all connectors are fictional demo data. Connectors are not road routes or evacuation guidance."})

@app.get("/api/admin/status")
def admin_status():
    # Never return the token or any secret material to the browser.
    return jsonify({"demo_reset_enabled": demo_reset_is_enabled()})


@app.post("/api/reset-demo")
def reset_demo():
    configured_token = os.getenv("DEMO_RESET_TOKEN", "").strip()
    if not demo_reset_is_enabled():
        # Keep the destructive endpoint unavailable on public deployments by default.
        return jsonify({"error": "Demo reset is disabled."}), 404
    supplied_token = request.headers.get("X-Admin-Token", "")
    if not demo_reset_token_matches(supplied_token, configured_token):
        return jsonify({"error": "Administrator authorization failed."}), 403
    with db() as conn:
        conn.execute("DELETE FROM assignments")
        conn.execute("DELETE FROM agent_logs")
        conn.execute("DELETE FROM households")
        conn.execute("DELETE FROM shelters")
        conn.execute("DELETE FROM vehicles")
        conn.execute("DELETE FROM settings")
        seed_demo(conn)
    return jsonify({"ok": True, "message": "Simulated demo data restored."})


@app.get("/api/health")
def health():
    return jsonify({"ok": True, "app": "JeevaRoute AI", "version": "6.0.1", "mode": "simulation-first prototype"})


init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG", "0") == "1")
