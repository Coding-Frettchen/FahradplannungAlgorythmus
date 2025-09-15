import osmnx as ox
import networkx as nx
import matplotlib.pyplot as plt

# Ort oder Koordinaten auswählen
stadt = "Mannheim, Deutschland"

# Straßennetz laden (hier: für Autos)
G = ox.graph_from_place(stadt, network_type="drive")

# In einfachen networkx-Graph umwandeln (für Labels einfacher)
G_undirected = nx.Graph(G)

# Knoten-Positionen aus OSM (Lat/Lon -> Projektions-Koordinaten)
pos = {n: (d["x"], d["y"]) for n, d in G_undirected.nodes(data=True)}

# Kantenlängen als Labels (ganzzahlig)
edge_labels = {
    (u, v): int(round(data["length"]))
    for u, v, data in G_undirected.edges(data=True)
    if "length" in data
}

plt.figure(figsize=(12, 12))
nx.draw(G_undirected, pos, node_size=10, edge_color="gray", with_labels=False)
nx.draw_networkx_edge_labels(G_undirected, pos, edge_labels=edge_labels, font_size=6)

plt.show()
