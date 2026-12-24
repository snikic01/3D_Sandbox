"""Crtanje animiranog creep-a (PyOpenGL). Svaki frejm se jednom snimi u display listu."""
import math
import os
import time

from OpenGL.GL import (
    GL_BLEND, GL_COMPILE, GL_ONE_MINUS_SRC_ALPHA, GL_SRC_ALPHA, GL_TRIANGLES,
    glBegin, glBlendFunc, glCallList, glColor4f, glDeleteLists, glDisable,
    glEnable, glEnd, glEndList, glGenLists, glGetIntegerv, glNewList,
    glPopMatrix, glPushMatrix, glRotatef, glScalef, glTranslatef, glVertex3f,
)

from renderer.creep_anim import ATTACK_HITS, DURATION, animate, load_creep

_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "creep", "creep.obj")
_FLESH = (0.80, 0.20, 0.30)   # ova boja iz .mtl se menja bojom jedinice
_STEPS = 20                   # frejmova po animaciji
_model = None
_frames = {}                  # (anim, frejm) -> trouglovi
_lists = {}                   # (boja, anim, frejm) -> display lista


def clear_creep_cache():
    for dl in _lists.values():
        glDeleteLists(dl, 1)
    _lists.clear()


def _frame(anim, i):
    global _model
    if _model is None:
        _model = load_creep(_PATH)
    if (anim, i) not in _frames:
        _frames[(anim, i)] = animate(_model, anim, DURATION[anim] * i / _STEPS)
    return _frames[(anim, i)]


def _emit(tris, base, alpha, tint, strength):
    glBegin(GL_TRIANGLES)
    for color, n, verts in tris:
        if color == _FLESH:
            color = base
        if tint is not None and strength > 0.0:
            k = min(1.0, strength)
            color = [c * (1 - k) + t * k for c, t in zip(color, tint)]
        shade = 0.89 + 0.055 * n[0] + 0.245 * n[1] + 0.16 * n[2]
        r, g, b = (max(0.0, min(1.0, c * shade)) for c in color[:3])
        glColor4f(r, g, b, max(0.05, min(1.0, alpha)))
        for v in verts:
            glVertex3f(*v)
    glEnd()


def _choose_frame(entity):
    """Vraća (animacija, frejm) na osnovu stanja jedinice."""
    cooldown = float(getattr(entity, "attack_cooldown", 1.2) or 1.2)
    timer = float(getattr(entity, "_attack_timer", 0.0) or 0.0)
    since_hit = cooldown - timer

    # nov udarac -> menja se ruka
    if since_hit < getattr(entity, "_creep_since", cooldown) - 0.05:
        entity._creep_hand = 1 - getattr(entity, "_creep_hand", 1)
    entity._creep_since = since_hit
    hand = getattr(entity, "_creep_hand", 0)

    d = DURATION["attack"]
    u = None
    if timer > 0.0 and 0.0 <= since_hit < 0.28:     # pogodak i povratak ruke
        u = ATTACK_HITS[hand] + since_hit / d
    elif 0.0 < timer < 0.2:                         # zamah pred sledeći udarac
        u = ATTACK_HITS[1 - hand] - timer / d
    if u is not None:
        return "attack", int(u % 1.0 * _STEPS) % _STEPS

    vel = getattr(entity, "vel", None)
    speed = math.hypot(vel[0], vel[2]) if vel is not None and len(vel) >= 3 else 0.0
    moving = speed > 0.08 or getattr(entity, "target_pos", None) is not None
    anim = "run" if moving else "idle"
    now = time.monotonic() + (id(entity) % 997) * 0.013   # da ne budu sinhronizovani
    return anim, int(now / DURATION[anim] % 1.0 * _STEPS) % _STEPS


def draw_creep(entity, yaw_deg, alpha=1.0, tint=None, tint_strength=0.0):
    pos, size = entity.pos, entity.size
    base = tuple(float(c) for c in (getattr(entity, "color", None) or (0.85, 0.25, 0.35))[:3])
    anim, i = _choose_frame(entity)

    use_blend = alpha < 0.999
    if use_blend:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    glPushMatrix()
    glTranslatef(float(pos[0]), float(pos[1]) - float(size[1]) * 0.5, float(pos[2]))
    glRotatef(yaw_deg, 0.0, 1.0, 0.0)
    scale = float(size[0]) / 0.8          # model je pravljen za size 0.8
    glScalef(scale, scale, scale)

    # 0x0B33 = GL_LIST_INDEX: ne sme se praviti lista unutar druge liste
    cache = not use_blend and (tint is None or tint_strength <= 0.0) and not glGetIntegerv(0x0B33)
    if cache:
        key = (base, anim, i)
        if key not in _lists:
            dl = glGenLists(1)
            glNewList(dl, GL_COMPILE)
            _emit(_frame(anim, i), base, 1.0, None, 0.0)
            glEndList()
            _lists[key] = dl
        glCallList(_lists[key])
    else:
        _emit(_frame(anim, i), base, alpha, tint, tint_strength)

    glPopMatrix()
    if use_blend:
        glDisable(GL_BLEND)
