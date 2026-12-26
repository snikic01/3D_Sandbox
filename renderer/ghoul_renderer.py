"""Crtanje animiranog ghoul-a (PyOpenGL) sa keširanjem display lista."""
import math
import os

from OpenGL.GL import (
    GL_COMPILE,
    GL_TRIANGLES,
    glBegin,
    glCallList,
    glColor3f,
    glDeleteLists,
    glEnd,
    glEndList,
    glGenLists,
    glNewList,
    glNormal3f,
    glPopMatrix,
    glPushMatrix,
    glRotatef,
    glScalef,
    glTranslatef,
    glVertex3f,
)

from renderer.ghoul_anim import animate, load_ghoul

_ASSET_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "assets", "ghoul"))
_STEPS = 12  # diskretizacija vremena za keširanje display lista
_model = None
_lists = {}  # (anim_name, step, tint_key) -> display_list_id


def _ensure_model():
    global _model
    if _model is None:
        _model = load_ghoul(_ASSET_DIR)
    return _model


def _tint_key(tint):
    if tint is None:
        return None
    return tuple(round(float(c), 3) for c in tint[:3])


def _build_list(anim_name, step, tint):
    model = _ensure_model()
    frames = model.get(anim_name) or model.get("idle") or model.get("base") or []
    n_frames = max(1, len(frames))
    frame_time = (step / _STEPS) * n_frames * 0.1
    tris = animate(model, name=anim_name, time=frame_time)

    dl = glGenLists(1)
    glNewList(dl, GL_COMPILE)
    glBegin(GL_TRIANGLES)
    for color, normal, verts in tris:
        if tint is not None:
            r = color[0] * tint[0]
            g = color[1] * tint[1]
            b = color[2] * tint[2]
        else:
            r, g, b = color[0], color[1], color[2]
        glColor3f(r, g, b)
        glNormal3f(normal[0], normal[1], normal[2])
        for x, y, z in verts:
            glVertex3f(x, y, z)
    glEnd()
    glEndList()
    return dl


def draw_ghoul(pos=(0.0, 0.0, 0.0), yaw=0.0, scale=1.0, anim="idle", t=0.0, tint=None):
    """Crta ghoul model na zadatoj poziciji, rotaciji (yaw u stepenima) i skali."""
    model = _ensure_model()
    state = anim if (anim in model and model[anim]) else ("idle" if model.get("idle") else "base")
    frames = model.get(state) or model.get("base") or []
    if not frames:
        return

    # Glatko mapiranje t na frameove animacije (bez zavisnosti od DURATION)
    fps = 12.0
    frame_idx = int(t * fps) % len(frames)
    step = int((frame_idx / len(frames)) * _STEPS) % _STEPS
    key = (state, step, _tint_key(tint))

    dl = _lists.get(key)
    if dl is None:
        dl = _build_list(state, step, tint)
        _lists[key] = dl

    glPushMatrix()
    glTranslatef(pos[0], pos[1], pos[2])
    if yaw:
        glRotatef(yaw, 0.0, 1.0, 0.0)
    if scale != 1.0:
        glScalef(scale, scale, scale)
    glCallList(dl)
    glPopMatrix()


def clean_ghoul_cache():
    """Briše keširane OpenGL display liste i resetuje model."""
    global _model
    for dl in _lists.values():
        try:
            glDeleteLists(dl, 1)
        except Exception:
            pass
    _lists.clear()
    _model = None

def draw_portable_ghoul(entity, alpha=1.0, tint=(1.0, 1.0, 1.0), tint_strength=0.0):
    """Adapter za scene_renderer.py (entitet + ghost preview)."""
    pos = getattr(entity, "pos", None)
    pos_tuple = tuple(float(x) for x in pos[:3]) if pos is not None and len(pos) >= 3 else (0.0, 0.0, 0.0)
    yaw = float(getattr(entity, "yaw", getattr(entity, "heading", 0.0)) or 0.0)

    size = getattr(entity, "size", None)
    explicit_scale = getattr(entity, "scale", None)
    if explicit_scale is not None:
        scale = float(explicit_scale)
    elif size is not None and len(size) >= 2:
        scale = float(size[1])
    else:
        scale = 1.0

    anim = getattr(entity, "anim_state", getattr(entity, "anim", None))
    if not anim:
        vel = getattr(entity, "vel", getattr(entity, "velocity", None))
        if vel is not None and len(vel) >= 2:
            speed = sum(float(x) * float(x) for x in vel) ** 0.5
        else:
            speed = 0.0
        anim = "walk" if speed > 0.05 else "idle"

    t = float(getattr(entity, "anim_time", getattr(entity, "age", 0.0)) or 0.0)

    effective_tint = None
    if tint_strength and tint_strength > 0.0:
        effective_tint = tuple(
            1.0 + (float(c) - 1.0) * min(1.0, float(tint_strength))
            for c in tint[:3]
        )

    draw_ghoul(pos=pos_tuple, yaw=yaw, scale=scale, anim=anim, t=t, tint=effective_tint)