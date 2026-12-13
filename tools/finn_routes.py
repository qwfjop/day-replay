"""Offline only. Run with the JSON from extract_osm.py and a scratch directory."""

import sys
import json
import pickle
from pathlib import Path
import networkx as nx
from make_sample_data import Network, road_network, subway_network, dist_m, BUS, BIKE, FOOT


def build(source, folder):
    osm = json.loads(Path(source).read_text())
    # Public gazetteer kept separate from the GPX tracks and used for uploads too.
    stations = [
        [s["lon"], s["lat"], s["ko"] or s["name"]]
        for s in osm["stations"]
        if s["station"] in ("subway", "light_rail") and (s["ko"] or s["name"])
    ]
    Path("sample_data/stations.json").write_text(json.dumps(stations, ensure_ascii=False, indent=1))
    xy = {int(k): v for k, v in osm["coords"].items()}

    def save(name, net):
        print(name, len(net.ids), flush=True)
        with (folder / (name + ".net")).open("wb") as f:
            pickle.dump(net, f)

    save("line2", subway_network(osm, xy, "서울 지하철 2호선:"))
    save("line6", subway_network(osm, xy, "서울 지하철 6호선:"))
    save("sillim", subway_network(osm, xy, "서울 경전철 신림선:"))
    train = nx.Graph()
    for w in osm["rails"]:
        if w.get("railway") == "rail" and not w.get("service"):
            for a, b in zip(w["nodes"], w["nodes"][1:]):
                train.add_edge(a, b, weight=dist_m(xy[a], xy[b]), kind="rail")
    save("train", Network(xy, train))
    for name, weights in [("foot", FOOT), ("bike", BIKE), ("bus", BUS), ("daejeon", BUS)]:
        roads = [r for r in osm["roads"] if (xy[r["nodes"][0]][0] < 37) == (name == "daejeon")]
        mode = "bus" if name == "daejeon" else name
        save(name, road_network({"roads": roads}, xy, weights, mode=mode, directed=mode == "bus"))


if __name__ == "__main__":
    build(sys.argv[1], Path(sys.argv[2]))
