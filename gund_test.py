import osmnx as ox
import networkx as nx
import matplotlib.pyplot as plt
from shapely.geometry import Point
import numpy as np
from scipy.spatial import Delaunay

# Ort oder Koordinaten auswählen
stadt = "Bad Kreuznach, Deutschland"

# Straßennetz laden (hier: für Autos)
G = ox.graph_from_place(stadt, network_type="drive")

# In einfachen networkx-Graph umwandeln (für Labels einfacher)
G_undirected = nx.Graph(G)

# Knoten-Positionen aus OSM (Lat/Lon -> Projektions-Koordinaten)
pos = {n: (d["x"], d["y"]) for n, d in G_undirected.nodes(data=True)}

# Kantenlängen als Labels (nur für längere Strecken > 100m)
edge_labels = {
    (u, v): int(round(data["length"]))
    for u, v, data in G_undirected.edges(data=True)
    if "length" in data and data["length"] > 100
}

plt.figure(figsize=(12, 12))
plt.axis('off')  # Achsen ausblenden für bessere Performance

# POIs abfragen: Schulen, Unis, Krankenhäuser
tags = {"amenity": ["school", "university", "hospital", "kindergarten"]}
pois = ox.features_from_place(stadt, tags)

# POIs als Nodes hinzufügen und mit nächstem Straßenknoten verbinden
poi_nodes = []
# Liste der ursprünglichen OSM-Nodes für die Suche nach dem nächsten Knoten
osm_nodes = list(G.nodes())

for idx, row in pois.iterrows():
    if row.geometry.geom_type == "Point":
        x, y = row.geometry.x, row.geometry.y
        
        # Finde nächsten Straßenknoten manuell
        min_dist = float('inf')
        nearest_node = None
        for node in osm_nodes:
            node_x = G.nodes[node]['x']
            node_y = G.nodes[node]['y']
            dist = ((node_x - x)**2 + (node_y - y)**2)**0.5
            if dist < min_dist:
                min_dist = dist
                nearest_node = node
        
        # Füge neuen Node hinzu
        poi_id = f"poi_{idx}"
        G_undirected.add_node(poi_id, x=x, y=y, amenity=row.get("amenity", "POI"))
        # Position für den POI-Node setzen
        pos[poi_id] = (x, y)
        poi_nodes.append((poi_id, x, y, row.get("amenity", "POI")))
        # Verbinde POI mit Straßenknoten
        G_undirected.add_edge(poi_id, nearest_node, length=min_dist)

# Kürzeste Wege zwischen allen POIs über Straßen finden (deine Version)
poi_path_edges = set()
for i, (poi1_id, x1, y1, _) in enumerate(poi_nodes):
    for poi2_id, x2, y2, _ in poi_nodes[i+1:]:
        try:
            path = nx.shortest_path(G_undirected, poi1_id, poi2_id, weight='length')
            for j in range(len(path)-1):
                poi_path_edges.add((path[j], path[j+1]))
                poi_path_edges.add((path[j+1], path[j]))
        except nx.NetworkXNoPath:
            print(f"Kein Weg gefunden zwischen {poi1_id} und {poi2_id}")

# 🔹 Delaunay-Triangulation auf den POIs (aber über Straßen gelegt)
delaunay_path_edges = set()
poi_coords = np.array([(x, y) for _, x, y, _ in poi_nodes])
poi_ids = [poi_id for poi_id, _, _, _ in poi_nodes]

if len(poi_coords) >= 3:
    tri = Delaunay(poi_coords)
    for simplex in tri.simplices:
        for i in range(3):
            a_idx = simplex[i]
            b_idx = simplex[(i+1) % 3]
            poi_a = poi_ids[a_idx]
            poi_b = poi_ids[b_idx]
            try:
                path = nx.shortest_path(G_undirected, poi_a, poi_b, weight='length')
                for j in range(len(path)-1):
                    delaunay_path_edges.add((path[j], path[j+1]))
                    delaunay_path_edges.add((path[j+1], path[j]))
            except nx.NetworkXNoPath:
                print(f"Kein Straßenweg zwischen {poi_a} und {poi_b}")

# Hauptstraßennetz zeichnen (alle Kanten außer den markierten)
non_poi_edges = [(u, v) for (u, v) in G_undirected.edges() 
                if (u, v) not in poi_path_edges 
                and (v, u) not in poi_path_edges
                and (u, v) not in delaunay_path_edges
                and (v, u) not in delaunay_path_edges]

delaunay_paths_edges = set()
poi_coords = np.array([(x ,y) for _, x, y, _ in poi_nodes])
poi_ids = [poi1_id for poi_id, _, _, _ in poi_nodes]

if len(poi_coords) >= 3:
    tri = Delaunay(poi_coords)
    delaunay_pairs = []
    for simplex in tri.simplices:
        for i in range(3):
            a_idx = simplex[i]
            b_idx = simplex[(i+1) % 3]
            poi_a = poi_ids[a_idx]
            poi_b = poi_ids[b_idx]
            delaunay_pairs.append((poi_a, poi_b))

delaunay_edges_simple = []

for poi_a, poi_b in delaunay_pairs:
    try:
        path = nx.shortest_path(G_undirected, poi_a, poi_b, weight='length')
        total_length = 0
        x1, y1 = pos[poi_a]
        x2, y2 = pos[poi_b]

        for j in range(len(path)-1):
            total_length += G_undirected[path[j]][path[j+1]].get("lenght",0)
        
        delaunay_edges_simple.append({
            "from": poi_a,
            "to": poi_b,
            "length": total_length,
            "cords": ((x1, y1),(x2, y2))
        })
    except nx.NetworkXNoPath:
        print("Fehler du Arsch")

# nx.draw_networkx_edges(G_undirected, pos,
#                      edgelist=non_poi_edges,
#                      edge_color="gray",
#                      width=0.5,
#                      alpha=0.6)

# POI-Verbindungswege in rot
nx.draw_networkx_edges(G_undirected, pos,
                      edgelist=list(poi_path_edges),
                      edge_color="red",
                      width=1.5,
                      alpha=0.7)

# Delaunay-über-Straßen in blau
nx.draw_networkx_edges(G_undirected, pos,
                      edgelist=list(delaunay_path_edges),
                      edge_color="blue",
                      width=1.5,
                      alpha=0.7)

# Knoten zeichnen
# nx.draw_networkx_nodes(G_undirected, pos,
#                      node_size=5,
#                      node_color="gray",
#                      alpha=0.6)

# Nur wichtige Straßenlängen anzeigen
nx.draw_networkx_edge_labels(G_undirected, pos, 
                          edge_labels=edge_labels, 
                          font_size=1,
                          font_color='darkgray')

# POIs hervorheben
for poi_id, x, y, amenity in poi_nodes:
    plt.scatter(x, y, s=100, label=amenity, marker="*", alpha=0.8)

# Legende kompakt darstellen
plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', borderaxespad=0.)

plt.tight_layout()
plt.show()
