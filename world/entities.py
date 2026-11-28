# Modul za definisanje podataka o objektima/entitetima u svijetu.
# Namjerno je odvojen od renderer/ sloja da opis objekata ne zavisi od OpenGL poziva.


def create_sample_objects():
    """Vraća početnu listu jednostavnih 3D objekata (kvadara/kocki) za testiranje scene."""
    return [
        # Svaki objekat ima centar (x, y, z), dimenzije (širina, visina, dubina) i RGB boju
        {"center": (0.0, 0.5, 0.0), "size": (1.0, 1.0, 1.0), "color": (0.25, 0.65, 0.95)},
        {"center": (3.0, 1.0, -3.0), "size": (2.0, 2.0, 2.0), "color": (0.90, 0.45, 0.25)},
        {"center": (-3.0, 0.75, -2.0), "size": (1.5, 1.5, 1.5), "color": (0.30, 0.80, 0.50)},
    ]