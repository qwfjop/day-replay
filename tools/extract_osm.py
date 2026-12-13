"""Extract roads, subway lines, stations and named places around south/central Seoul."""
import json
import sys

import osmium

SOUTH, NORTH, WEST, EAST = 37.44, 37.60, 126.88, 127.13


def inside(lat, lon):
    return (SOUTH <= lat <= NORTH and WEST <= lon <= EAST) or (36.30 <= lat <= 36.39 and 127.33 <= lon <= 127.45)


class Handler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.coords = {}
        self.roads = []
        self.rails = {}
        self.routes = []
        self.stations = []
        self.places = []

    def node(self, n):
        if not n.location.valid() or not inside(n.location.lat, n.location.lon):
            return
        tags = n.tags
        if tags.get("railway") == "station" or tags.get("public_transport") == "station":
            self.stations.append({"id": n.id, "name": tags.get("name", ""), "ko": tags.get("name:ko", ""),
                                  "station": tags.get("station", ""), "subway": tags.get("subway", ""),
                                  "lat": n.location.lat, "lon": n.location.lon})
        if "name" in tags:
            self.places.append({"name": tags["name"], "lat": n.location.lat, "lon": n.location.lon,
                                "kind": tags.get("amenity") or tags.get("shop") or tags.get("building") or
                                tags.get("leisure") or tags.get("tourism") or tags.get("railway") or ""})

    def way(self, w):
        tags = w.tags
        highway, railway = tags.get("highway"), tags.get("railway")
        named = "name" in tags and ("building" in tags or "amenity" in tags or "leisure" in tags or "shop" in tags)
        if not (highway or railway in ("subway", "rail", "light_rail") or named):
            return
        try:
            points = [(node.ref, node.location.lat, node.location.lon) for node in w.nodes if node.location.valid()]
        except osmium.InvalidLocationError:
            return
        if not points or not any(inside(lat, lon) or (railway == "rail" and 36.3 < lat < 37.56 and 126.8 < lon < 127.5) for _, lat, lon in points):
            return
        if named:
            lat = sum(p[1] for p in points) / len(points)
            lon = sum(p[2] for p in points) / len(points)
            self.places.append({"name": tags["name"], "lat": lat, "lon": lon,
                                "kind": tags.get("building") or tags.get("amenity") or tags.get("leisure") or ""})
        if not (highway or railway):
            return
        for ref, lat, lon in points:
            self.coords[ref] = (round(lat, 7), round(lon, 7))
        record = {"id": w.id, "nodes": [p[0] for p in points]}
        for key in ("highway", "railway", "name", "oneway", "foot", "bicycle", "access", "area", "service",
                    "tunnel", "bus", "psv", "sidewalk", "level"):
            if key in tags:
                record[key] = tags[key]
        if highway:
            self.roads.append(record)
        else:
            self.rails[w.id] = record

    def relation(self, r):
        tags = r.tags
        if tags.get("route") not in ("subway", "light_rail", "train", "bus"):
            return
        if tags.get("route") == "bus" and tags.get("ref") not in ("5511", "5513", "750A", "750B", "5516"):
            return
        members = [{"type": m.type, "ref": m.ref, "role": m.role} for m in r.members]
        self.routes.append({"id": r.id, "route": tags.get("route"), "name": tags.get("name", ""),
                            "ref": tags.get("ref", ""), "members": members})


handler = Handler()
handler.apply_file(sys.argv[1], locations=True, idx="flex_mem")
# Keep only rail ways and routes touching the area.
route_ways = {m["ref"] for r in handler.routes for m in r["members"] if m["type"] == "w"}
handler.routes = [r for r in handler.routes if any(m["ref"] in handler.rails or m["type"] == "w" and m["ref"] in route_ways
                                                    for m in r["members"])]
out = {
    "coords": {str(k): v for k, v in handler.coords.items()},
    "roads": handler.roads,
    "rails": list(handler.rails.values()),
    "routes": handler.routes,
    "stations": handler.stations,
    "places": handler.places,
}
with open(sys.argv[2], "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)
print("roads", len(handler.roads), "rails", len(handler.rails), "routes", len(handler.routes),
      "stations", len(handler.stations), "places", len(handler.places), "nodes", len(handler.coords))
