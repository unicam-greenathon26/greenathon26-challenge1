"""Height and surface for the Camerino miniature, in local east/north metres."""
import json
from math import cos, radians
from pathlib import Path

import bpy
import numpy as np

from model import paint, surface

HERE = Path(__file__).resolve().parent
CENTRE = (-360, -258)


def town_data():
    path = HERE.parents[1] / 'frontend/public/game/assets/town/town.json'
    return json.loads(path.read_text(encoding='utf-8'))


def blend(a, b, amount):
    mix = np.clip(amount, 0, 1)[..., None]
    return np.asarray(a)*(1-mix) + np.asarray(b)*mix


class Ridge:
    """Smooth the surface model by one sample to soften roofs and vegetation.

    The game snapshot measures south from the origin. Blender measures north.
    The model sits on a plinth 520 m above sea level, with modest exaggeration.
    """
    base = 520
    scale = 1.16

    def __init__(self, town):
        dem = json.loads((HERE / 'relief.json').read_text(encoding='utf-8'))
        self.credit = dem['credit']
        lon, lat = town['origin']
        to_metres = np.array([111195*cos(radians(lat)), 111195])
        self.origin = (np.array(dem['firstSample']) - (lon, lat))*to_metres
        self.step = np.array(dem['step'])*to_metres
        heights = np.array(dem['metres'], dtype=float)
        for axis in (0, 1):
            heights = np.apply_along_axis(
                lambda row: np.convolve(np.pad(row, 2, mode='edge'),
                                        [.06, .24, .4, .24, .06], mode='valid'), axis, heights)
        self.z = (heights - self.base)*self.scale

    def height(self, x, y):
        """Bilinear samples at a single point or at a whole mesh of points."""
        u, v = (x-self.origin[0])/self.step[0], (y-self.origin[1])/self.step[1]
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        if np.any((i < 0) | (j < 0) | (i+1 >= self.z.shape[1]) | (j+1 >= self.z.shape[0])):
            raise ValueError('Relief request beyond the cropped grid')
        a, b = u-i, v-j
        return ((1-b)*((1-a)*self.z[j, i] + a*self.z[j, i+1]) +
                b*((1-a)*self.z[j+1, i] + a*self.z[j+1, i+1]))

    def surface(self, spacing=4):
        axis = np.arange(-1080, 1081, spacing)
        n = len(axis)
        x, y = np.meshgrid(axis+CENTRE[0], axis+CENTRE[1])
        z = self.height(x, y)
        # Warm paper on top, cooler fields on the lower slopes. The subtle
        # printed bands are tied to the same height field as the masonry.
        mottling = (4*np.sin(.018*x+.03*y) + 2.5*np.cos(.036*x-.022*y) +
                    2*np.cos(.066*x+.04*y))
        rgb = blend(paint('779783'), paint('BBC085'), (z+mottling-46)/75)
        rgb = blend(rgb, paint('DDC599'), (z+mottling-120)/35)
        contour = (z/self.scale) % 12
        rgb *= (1-.12*np.exp(-np.minimum(contour, 12-contour)**2/.75))[..., None]
        vertices = np.stack((x, y, z), axis=-1).reshape(-1, 3)
        idx = np.arange(n*n).reshape(n, n)[:-1, :-1].ravel()
        faces = np.stack((idx, idx+1, idx+n+1, idx+n), axis=-1)
        mesh = bpy.data.meshes.new('Ridge')
        mesh.from_pydata(vertices.tolist(), [], faces.tolist())
        mesh.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
        rgba = np.ones((n*n, 4), dtype=np.float32)
        rgba[:, :3] = rgb.reshape(-1, 3)
        colour = mesh.color_attributes.new(name='Glaze', type='BYTE_COLOR', domain='POINT')
        colour.data.foreach_set('color', rgba.ravel())
        mesh.color_attributes.active_color = colour
        mesh.materials.append(surface('Paint'))
        land = bpy.data.objects.new('Camerino • GLO-30', mesh)
        land['Source'] = self.credit
        bpy.context.collection.objects.link(land)
