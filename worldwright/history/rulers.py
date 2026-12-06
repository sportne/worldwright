"""The saved rulers record, kept compact: a reign keeps only what cannot be derived.

A reign is r{k} by its position. Its predecessor is the reign before it at the same seat. A
reign that began with an event takes that event's year as its start. A ruler who died ends in
the year the next reign at the seat begins, and with the event it begins with, when that reign
begins as the ruler dies. Any other reign that ended keeps the event it ended in, taking its
year, or else its end. An heir's, a contested or a restored reign's house is its predecessor's;
a rebel restoring its line names its house; every other reign founds a house, h{n} in order,
seated at its capital, and a breakaway's house is a cadet of the house whose ruler died in the crisis.
"""


def compact(reigns):
    """The saved form of full reign records."""
    rows, seen, after = [], set(), {}
    for r in reigns:
        if r["predecessor"]:
            after[r["predecessor"]] = r
    for r in reigns:
        row = {"polity": r["polity"], "began": r["began"]}
        if r["start_event"]:
            row["start_event"] = r["start_event"]
        else:
            row["start"] = r["start"]
        if r["began"] not in ("heir", "contested", "restored") and r["house"] in seen:
            row["house"] = r["house"]
        seen.add(r["house"])
        if r["ended"]:
            row["ended"] = r["ended"]
            nxt = after.get(r["id"])
            follows = nxt and (nxt["start"], nxt["start_event"]) == (r["end"], r["end_event"])
            if r["ended"] != "died" or not follows:
                row |= {"end_event": r["end_event"]} if r["end_event"] else {"end": r["end"]}
        rows.append(row)
    return {"reigns": rows}


def expand(rulers, events):
    """Full reign and house records from the saved form; events is the history's event list."""
    year = {e["id"]: e["year"] for e in events}
    rows = rulers["reigns"]
    reigns, houses, last = [], [], {}
    for k, row in enumerate(rows):
        rid, p = f"r{k + 1}", row["polity"]
        before = reigns[last[p]] if p in last else None
        start_event = row.get("start_event")
        reign = {
            "id": rid,
            "polity": p,
            "house": row.get("house"),
            "start": year[start_event] if start_event else row["start"],
            "end": None,
            "began": row["began"],
            "ended": row.get("ended"),
            "predecessor": before["id"] if before else None,
            "start_event": start_event,
            "end_event": row.get("end_event"),
        }
        if before is not None and before["ended"] == "died" and before["end"] is None:
            before |= {"end": reign["start"], "end_event": start_event}
        if "end" in row or "end_event" in row:
            reign["end"] = year[reign["end_event"]] if reign["end_event"] else row["end"]
        if reign["house"] is None:
            if reign["began"] in ("heir", "contested", "restored"):
                reign["house"] = before["house"]
            else:
                reign["house"] = f"h{len(houses) + 1}"
                houses.append({"id": reign["house"], "seat": p, "founder": rid})
        last[p] = k
        reigns.append(reign)
    # A breakaway's house is a cadet of the house whose ruler died in the crisis.
    events_by_id = {e["id"]: e for e in events if e["type"] == "succession_crisis"}
    ended_in = {(r["polity"], r["end_event"]): r for r in reigns if r["end_event"]}
    for h in houses:
        founder = reigns[int(h["founder"][1:]) - 1]
        if founder["began"] == "breakaway":
            crisis = events_by_id[founder["start_event"]]
            h["cadet_of"] = ended_in[crisis["site"], crisis["id"]]["house"]
    return {"reigns": reigns, "houses": houses}


def recorded(record):
    """A saved history's full reigns and houses; none before generator 15."""
    if "rulers" not in record:
        return {"reigns": [], "houses": []}
    return expand(record["rulers"], record["events"])
