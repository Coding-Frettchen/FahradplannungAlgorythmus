import osmnx as ox
import networkx as nx
import matplotlib.pyplot as plt
from shapely.geometry import Point
import numpy as np
from scipy.spatial import Delaunay

# Ort oder Koordinaten auswählen
stadt = "Bingen am Rhein, Deutschland"

# Straßennetz laden (für Autos)
G = ox.graph_from_place(stadt, network_type="drive")
G_undirected = nx.Graph(G)

# Knoten-Positionen aus OSM
pos = {n: (d["x"], d["y"]) for n, d in G_undirected.nodes(data=True)}

# POIs abfragen
tags = {"amenity": ["school", "university", "hospital", "kindergarten"]}
pois = ox.features_from_place(stadt, tags)

# POIs als Nodes hinzufügen und mit nächstem Straßenknoten verbinden
poi_nodes = []
osm_nodes = list(G.nodes())
for idx, row in pois.iterrows():
    if row.geometry.geom_type == "Point":
        x, y = row.geometry.x, row.geometry.y
        min_dist = float('inf')
        nearest_node = None
        for node in osm_nodes:
            node_x, node_y = G.nodes[node]['x'], G.nodes[node]['y']
            dist = ((node_x - x)**2 + (node_y - y)**2)**0.5
            if dist < min_dist:
                min_dist = dist
                nearest_node = node
        poi_id = f"poi_{idx}"
        G_undirected.add_node(poi_id, x=x, y=y, amenity=row.get("amenity", "POI"))
        pos[poi_id] = (x, y)
        poi_nodes.append((poi_id, x, y, row.get("amenity", "POI")))
        G_undirected.add_edge(poi_id, nearest_node, length=min_dist)

# Delaunay-Triangulation vereinfachen
poi_coords = np.array([(x, y) for _, x, y, _ in poi_nodes])
poi_ids = [poi_id for poi_id, _, _, _ in poi_nodes]

if len(poi_coords) >= 3:
    tri = Delaunay(poi_coords)  # Joggle input, verhindert Qhull Fehler
    delaunay_pairs = []
    for simplex in tri.simplices:
        for i in range(3):
            a_idx = simplex[i]
            b_idx = simplex[(i+1) % 3]
            poi_a, poi_b = poi_ids[a_idx], poi_ids[b_idx]
            delaunay_pairs.append((poi_a, poi_b))

# Vereinfachte Delaunay-Kanten
delaunay_edges_simple = []
for poi_a, poi_b in delaunay_pairs:
    try:
        path = nx.shortest_path(G_undirected, poi_a, poi_b, weight='length')
        total_length = sum(G_undirected[path[j]][path[j+1]].get('length',0) for j in range(len(path)-1))
        x1, y1 = pos[poi_a]
        x2, y2 = pos[poi_b]
        delaunay_edges_simple.append({
            "from": poi_a,
            "to": poi_b,
            "length": total_length,
            "coords": ((x1, y1),(x2, y2))
        })
    except nx.NetworkXNoPath:
        continue

# Toggle für das gesamte Straßennetz
show_full_network = True  # True = gesamtes Netz, False = nur Delaunay + POIs

plt.figure(figsize=(12,12))
plt.axis('off')

# Optional: gesamtes Straßennetz zeichnen
if show_full_network:
    nx.draw_networkx_edges(G_undirected, pos,
                           edge_color="lightgray",
                           width=0.5,
                           alpha=0.6)

# POIs plotten
for poi_id, x, y, amenity in poi_nodes:
    plt.scatter(x, y, s=100, label=amenity, marker='*', alpha=0.8)

# Delaunay-Kanten als gerade Linien
for edge in delaunay_edges_simple:
    (x1, y1), (x2, y2) = edge['coords']
    plt.plot([x1, x2], [y1, y2], c='blue', linewidth=2)
    mid_x, mid_y = (x1+x2)/2, (y1+y2)/2
    plt.text(mid_x, mid_y, f"{int(edge['length'])}m", fontsize=8, color='black')

plt.legend(bbox_to_anchor=(1.05,1), loc='upper left', borderaxespad=0.)
plt.tight_layout()
plt.show()