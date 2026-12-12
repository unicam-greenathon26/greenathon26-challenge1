"""Refresh the small elevation grid from a local Copernicus GLO-30 tile.

Optional preparation outside Blender, using rasterio. The grid and its source
notice travel together. No raster or network access is needed to draw the map.
"""
import argparse
import hashlib
import json
from pathlib import Path

import rasterio
from rasterio.windows import Window

TILE = 'Copernicus_DSM_COG_10_N43_00_E013_00_DEM'
NOTICE = ('produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus '
          'Defence and Space GmbH 2014-2018 provided under COPERNICUS by the '
          'European Union and ESA; all rights reserved.')


def extract(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with rasterio.open(path) as src:
        if src.crs.to_epsg() != 4326 or (src.height, src.width) != (3600, 3600):
            raise ValueError(f'Expected the 1 arc-second {TILE} tile')
        row, col = src.index(13.06873, 43.13544)
        if (row, col) != (3112, 247):
            raise ValueError('This tile does not match the ridge at Camerino')
        crop = Window(col-55, row-41, 111, 83)
        elevation = src.read(1, window=crop, masked=True)
        if elevation.mask.any() or elevation.min() < 0:
            raise ValueError('Elevation grid is incomplete')
        return dict(
            credit=NOTICE, source=f'https://copernicus-dem-30m.s3.amazonaws.com/{TILE}/{TILE}.tif',
            sha256=digest, firstSample=src.xy(crop.row_off, crop.col_off),
            step=[src.transform.a, src.transform.e],
            metres=elevation.round().astype(int).tolist(),
        )


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('tile', type=Path)
    meta = extract(args.parse_args().tile)
    rows = meta.pop('metres')
    with Path(__file__).with_name('relief.json').open('w', encoding='utf-8') as file:
        file.write(json.dumps(meta, ensure_ascii=False, indent=2)[:-2])
        file.write(',\n  "metres": [\n    ')
        file.write(',\n    '.join(json.dumps(row, separators=(',', ':')) for row in rows))
        file.write('\n  ]\n}\n')
