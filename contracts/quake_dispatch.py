# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *
from decimal import Decimal
import json

SOURCE = "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&eventid="
ROLES = ("ACCESS_REVIEW", "COMMUNICATIONS_CHECK", "SUPPLY_COUNT")


def demand(ok, error):
    if not ok:
        raise ValueError(error)


def pack(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def wallet(value):
    return (type(value) is str and len(value) == 42 and value.startswith("0x")
            and all(c in "0123456789abcdef" for c in value[2:])
            and value != "0x" + "0"*40)


def event_record(identifier):
    response = gl.nondet.web.get(SOURCE + identifier)
    demand(response.status == 200 and len(response.body) <= 3000000, "CATALOG_UNAVAILABLE")
    event = json.loads(response.body, parse_float=Decimal)
    p = event["properties"]
    demand(event["id"] == identifier and p["type"] == "earthquake", "EVENT_MISMATCH")
    mag = p["mag"]
    demand(type(mag) in (Decimal, int) and -2 <= mag <= 10, "INVALID_MAGNITUDE")
    demand(type(p["time"]) is int and p["time"] > 0 and type(p["updated"]) is int
           and p["updated"] >= p["time"], "INVALID_EVENT_TIME")
    demand(p["status"] in ("automatic", "reviewed"), "UNKNOWN_REVIEW_STATUS")
    return {"id": identifier, "magnitude": format(mag, ".2f"), "milli": int(mag * 1000),
            "status": p["status"], "time": p["time"], "revision": p["updated"]}


def observe(identifier):
    def fetch():
        return pack(event_record(identifier))

    def validate(proposal):
        if not isinstance(proposal, gl.vm.Return):
            return False
        try:
            return proposal.calldata == fetch()
        except Exception:
            return False

    return json.loads(gl.vm.run_nondet_unsafe(fetch, validate))


class QuakeDispatch(gl.Contract):
    records: TreeMap[str, str]
    count: u256

    def __init__(self):
        self.count = u256(0)

    @gl.public.write
    def open_case(self, event_id: str, roster_json: str) -> str:
        demand(5 <= len(event_id) <= 20 and all(c in "abcdefghijklmnopqrstuvwxyz0123456789" for c in event_id),
               "INVALID_EVENT_ID")
        owner = str(gl.message.sender_address).lower()
        key = owner + ":" + event_id
        demand(not self.records.get(key, ""), "CASE_EXISTS")
        demand(len(roster_json) <= 256, "ROSTER_TOO_LARGE")
        roster = json.loads(roster_json)
        demand(type(roster) is list and len(roster) == 3 and all(wallet(x) for x in roster)
               and len(set(roster)) == 3 and owner not in roster, "INVALID_ROSTER")
        self.records[key] = pack({"owner": owner, "event": event_id, "roster": roster,
                                  "state": "PENDING", "tasks": {}})
        return key

    def _get(self, key):
        value = self.records.get(key, "")
        demand(bool(value), "CASE_NOT_FOUND")
        return json.loads(value)

    @gl.public.write
    def activate(self, key: str) -> None:
        case = self._get(key)
        demand(case["state"] in ("PENDING", "UNREVIEWED"), "ALREADY_DECIDED")
        record = observe(case["event"])
        case["observation"] = record
        if record["status"] == "automatic":
            case["state"] = "UNREVIEWED"
        elif record["milli"] < 7200:
            case["state"] = "BELOW_POLICY"
        else:
            count = 3 if record["milli"] >= 7800 else 2
            case["tasks"] = {role: {"assignee": case["roster"][i], "state": "OFFERED"}
                             for i, role in enumerate(ROLES[:count])}
            case["state"] = "ACTIVE"
        self.records[key] = pack(case)

    @gl.public.write
    def submit(self, key: str, role: str, digest: str) -> None:
        case = self._get(key)
        demand(case["state"] == "ACTIVE", "CASE_NOT_ACTIVE")
        task = case["tasks"].get(role)
        demand(task is not None and task["assignee"] == str(gl.message.sender_address).lower(), "ASSIGNEE_ONLY")
        demand(task["state"] in ("OFFERED", "RETURNED"), "TASK_ALREADY_SUBMITTED")
        demand(len(digest) == 64 and all(c in "0123456789abcdef" for c in digest), "BAD_REPORT_DIGEST")
        demand(digest != task.get("digest"), "REUSE_REPORT")
        task.update({"state": "SUBMITTED", "digest": digest, "revision": task.get("revision", 0)+1})
        self.records[key] = pack(case)

    @gl.public.write
    def review(self, key: str, role: str, revision: int, accept: bool) -> None:
        case = self._get(key)
        demand(case["owner"] == str(gl.message.sender_address).lower(), "OWNER_ONLY")
        demand(case["state"] == "ACTIVE", "CASE_NOT_ACTIVE")
        task = case["tasks"].get(role)
        demand(task is not None and task["state"] == "SUBMITTED" and task["revision"] == revision,
               "STALE_REPORT")
        task["state"] = "VERIFIED" if accept else "RETURNED"
        if all(item["state"] == "VERIFIED" for item in case["tasks"].values()):
            case["state"] = "CLOSED"
        self.records[key] = pack(case)

    @gl.public.view
    def get_case(self, key: str) -> str:
        return pack(self._get(key))
