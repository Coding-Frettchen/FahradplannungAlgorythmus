import numpy as np
import matplotlib.pyplot as plt

# Parameter für das Beispiel
k_c = 100000  # Baukosten Euro/km
v = 18        # km/h (konstante Geschwindigkeit)
k = 20        # Zeitkostensatz Euro/h

# Funktion f(L)
def f(L):
    return k_c * L + k * (L / v)

# Ableitung f'(L) (konstant, da lineare Funktion)
def f_prime(L):
    return k_c + k / v

# Länge der Strecke (L), hier von 0 bis 5 km
L = np.linspace(0, 5, 500)

# Funktionswerte und Ableitung
f_values = f(L)
f_prime_values = f_prime(L)

# Simulation der Optimierung: Wir suchen Minima (bei einer linearen Funktion kein Minimum außer am Rand)
min_index = 0  # Minimum am linken Rand (0 km Strecke)
f_min = f_values[min_index]
L_min = L[min_index]

# Plot
plt.figure(figsize=(10,6))
plt.plot(L, f_values, label='Zielfunktion f(L)')
plt.axvline(L_min, color='red', linestyle='--', label=f'Minimum bei L={L_min:.2f} km')
plt.axhline(f_min, color='red', linestyle='--')
plt.plot(L, f_prime_values * np.ones_like(L), label="Ableitung f'(L)", linestyle=':')
plt.title('Optimierung der Kostenfunktion im Radwegebau')
plt.xlabel('Streckenlänge L (km)')
plt.ylabel('Kosten in Euro')
plt.legend()
plt.grid(True)
plt.show()