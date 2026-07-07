"""Gestión de configuración y perfiles del crosshair.

Guarda todo en un único archivo JSON en la carpeta del usuario
(%APPDATA%\\CrosshairOverlay\\config.json en Windows).
"""

import copy
import json
import os

# --- Formas disponibles (clave interna -> nombre visible) ---
SHAPES = {
    "cross": "Cruz clásica",
    "cross_dot": "Cruz + punto",
    "dot": "Solo punto",
    "circle": "Círculo",
    "circle_dot": "Círculo + punto",
    "cross_circle": "Cruz + círculo",
    "t": "Forma en T",
    "x": "Aspa (X)",
}

# --- Presets de color pensados para daltonismo / baja visión ---
# Colores de alto contraste que suelen destacar sobre la mayoría de fondos.
COLOR_PRESETS = [
    ("Magenta", "#FF00FF"),
    ("Cian", "#00FFFF"),
    ("Amarillo", "#FFFF00"),
    ("Verde lima", "#00FF00"),
    ("Naranja", "#FF7F00"),
    ("Blanco", "#FFFFFF"),
    ("Rojo puro", "#FF0000"),
    ("Rosa fuerte", "#FF1493"),
]

DEFAULT_PROFILE = {
    "shape": "cross_dot",
    "color": "#FF00FF",          # magenta: muy visible para daltonismo rojo-verde
    "outline": True,             # contorno negro = clave para verla sobre cualquier fondo
    "outline_color": "#000000",
    "outline_thickness": 2,
    "size": 12,                  # longitud de los brazos
    "thickness": 2,              # grosor de línea
    "gap": 4,                    # hueco central
    "dot_size": 3,               # radio del punto central
    "circle_radius": 16,         # radio del círculo
    "opacity": 100,              # 0-100
    "offset_x": 0,               # ajuste fino horizontal
    "offset_y": 0,               # ajuste fino vertical
    "monitor": 0,                # índice del monitor
}


def _config_dir():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "CrosshairOverlay")


class Config:
    def __init__(self):
        self.dir = _config_dir()
        self.path = os.path.join(self.dir, "config.json")
        self.data = {
            "active": "Predeterminado",
            "profiles": {"Predeterminado": copy.deepcopy(DEFAULT_PROFILE)},
        }
        self.load()

    # -- perfil activo --
    @property
    def active(self):
        return self.data["active"]

    @property
    def current(self):
        return self.data["profiles"][self.data["active"]]

    def profile_names(self):
        return list(self.data["profiles"].keys())

    def set_active(self, name):
        if name in self.data["profiles"]:
            self.data["active"] = name
            self.save()

    def next_profile(self):
        names = self.profile_names()
        if len(names) <= 1:
            return self.active
        i = (names.index(self.active) + 1) % len(names)
        self.data["active"] = names[i]
        self.save()
        return self.active

    def save_as(self, name):
        self.data["profiles"][name] = copy.deepcopy(self.current)
        self.data["active"] = name
        self.save()

    def reset_current(self):
        """Restablece el perfil activo a los valores por defecto."""
        self.data["profiles"][self.data["active"]] = copy.deepcopy(DEFAULT_PROFILE)
        self.save()

    def delete(self, name):
        if name in self.data["profiles"] and len(self.data["profiles"]) > 1:
            del self.data["profiles"][name]
            if self.data["active"] == name:
                self.data["active"] = self.profile_names()[0]
            self.save()

    # -- persistencia --
    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            profiles = loaded.get("profiles", {})
            if profiles:
                # completar claves que falten con los valores por defecto
                for name, prof in profiles.items():
                    merged = copy.deepcopy(DEFAULT_PROFILE)
                    merged.update(prof)
                    profiles[name] = merged
                self.data["profiles"] = profiles
                active = loaded.get("active")
                self.data["active"] = active if active in profiles else next(iter(profiles))
        except (FileNotFoundError, json.JSONDecodeError, KeyError):
            pass  # usamos los valores por defecto

    def save(self):
        try:
            os.makedirs(self.dir, exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except OSError:
            pass
