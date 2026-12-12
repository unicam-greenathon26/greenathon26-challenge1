"""Identify the surface under each swatch before ambient shadow darkens it.

The tabletop uses one mesh per hinge. A scalar glTF attribute lets the
viewer vary the finish without splitting every button into another draw.
"""
from functools import lru_cache

import numpy as np
from actors import BLUE, BROWN, DARK, GOLD, GREEN, IVORY, LEATHER, RED, SUN
from model import paint
from scenery import WOOD

# In the same order as the material table in game/js/finishes.js.
PAINT, CLOTH, BRASS, OAK, HIDE, GLASS, DOWN, PAPER, GLAZE, IRIDESCENT = range(10)
UNIFORM = {paint(c) for c in (RED, BLUE, GREEN, IVORY, DARK, '274B8D', '353350', 'F9B242',
                              '812E3F', '832349', '225C75', '602148', '933845', '2E507D', '933C63')}
TRIM = {paint(GOLD), paint(SUN)}
SHOE = {paint(c) for c in (LEATHER, BROWN, '452729', '994D29')}


@lru_cache(None)
def recipe(piece, material, colour):
    if piece=='Fontana' and colour in (paint('329BA7'),paint('59C9CE')):
        return GLASS
    if piece in ('Owl blink', 'Wink', 'Blink', 'Gaze', 'Cascade', 'Jet', 'Ripples', 'Spindrift'):
        return GLASS
    if material == 'Gilt' or piece in ('Campana', 'Battaglio', 'Tolling bell'):
        return BRASS
    if material == 'Enamel':
        return GLAZE
    if piece in ('Flight feather', 'Primary feathers', 'Tail fan', 'Ostrich plume', 'Pip', 'Owl gaze'):
        return GLAZE if colour in TRIM or colour==paint('FFA727') else DOWN
    if piece == 'Colombino':
        from doves import JADE, VIOLET, IRIS
        if colour in (paint(JADE),paint(VIOLET)):
            return IRIDESCENT
        if colour in (paint(IRIS),paint('160B22'),paint('FFF5DB')):
            return GLASS
        return DOWN
    if piece == 'Piume':
        return DOWN
    if piece == 'Swallowtail':
        return CLOTH
    if piece=='Macaone' and colour==paint('162941'):
        return GLASS
    if piece == 'Grip':
        return GLAZE
    if piece == 'Drumstick':
        return BRASS if colour in TRIM else OAK
    if piece in ('Paper ribbon', 'Coriandoli', 'Page turn', 'Frontispiece'):
        return PAPER
    if colour in TRIM:
        return BRASS
    if piece=='Satchel':
        return HIDE
    if piece=='Parchment':
        return HIDE if colour==paint(LEATHER) else PAPER
    if piece in ('Di Mezzo','Muralto','Sossanta'):
        return CLOTH if colour in UNIFORM else OAK
    if piece in ('Bunting', 'Standard', 'Grosgrain', 'Silk pleats', 'Traguardo'):
        return CLOTH
    if piece in ('Doublet', 'Smile', 'Sleeve', 'Hip', 'Knee', 'Cuff', 'Boot', 'Balance', 'Hand',
                 'Face', 'Applause'):
        if colour in UNIFORM:
            return CLOTH
        if colour in SHOE:
            return HIDE
    if piece in ('Gilt cover', 'Bound volume', 'Open book'):
        return PAPER if colour in (paint(IVORY),paint('FFFAEF'),paint('F9E2B6')) else HIDE
    if colour == paint(WOOD):
        return OAK
    if piece == 'Shelves':
        if colour in (paint(LEATHER),paint('76422D')):
            return OAK
        return PAPER if colour==paint(IVORY) else HIDE
    if piece == 'The archive' and colour in (paint(RED),paint('922C39')):
        return CLOTH
    return PAINT


def mark_finishes(parts):
    for part in parts:
        if not part.points or part.finish == 'Light':
            continue
        name = part.obj.name.split('.')[0]
        codes = np.array([recipe(name,part.finish,c) for c in part.colors],dtype=np.float32)
        if any(len({codes[i] for i in face}) != 1 for face in part.faces):
            raise ValueError(f'One face spans two finishes on {part.obj.name}')
        layer = part.obj.data.attributes.new('_FINISH', type='FLOAT', domain='POINT')
        layer.data.foreach_set('value',codes)
