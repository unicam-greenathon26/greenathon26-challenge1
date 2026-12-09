"""Split the generated row of four figurines into four transparent avatar images.
usage: build_avatars.py <sheet.png> <out_dir>"""
import sys
import numpy as np
import cv2

src, out = sys.argv[1:3]
bgr = cv2.imread(src, cv2.IMREAD_COLOR)
h, w = bgr.shape[:2]
img = bgr.astype(np.float32)
border = np.concatenate([img[:6].reshape(-1, 3), img[-6:].reshape(-1, 3), img[:, :6].reshape(-1, 3), img[:, -6:].reshape(-1, 3)])
bg = np.median(border, axis=0)
k = np.clip((img @ bg) / float(bg @ bg), 0.45, 1.06)
isbg = (np.linalg.norm(img - k[..., None] * bg, axis=2) < 20).astype(np.uint8)
n, lab = cv2.connectedComponents(isbg, connectivity=4)
edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
fg = (~np.isin(lab, edge[edge != 0])).astype(np.uint8)
fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
n, lab, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
blobs = sorted(range(1, n), key=lambda i: -stats[i, cv2.CC_STAT_AREA])[:4]
blobs.sort(key=lambda i: stats[i, cv2.CC_STAT_LEFT])
print('figures found:', len(blobs), [int(stats[i, cv2.CC_STAT_AREA]) for i in blobs])
for idx, i in enumerate(blobs, 1):
    x, y, bw, bh = (int(stats[i, c]) for c in (cv2.CC_STAT_LEFT, cv2.CC_STAT_TOP, cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT))
    pad = 10
    x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(w, x + bw + pad), min(h, y + bh + pad)
    m = (lab[y0:y1, x0:x1] == i).astype(np.uint8)
    m = cv2.erode(m, np.ones((3, 3), np.uint8))
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
    rgba = np.dstack([bgr[y0:y1, x0:x1], (a * 255).astype(np.uint8)])
    H = 560
    rgba = cv2.resize(rgba, (max(1, round(rgba.shape[1] * H / rgba.shape[0])), H), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'{out}/avatar-{idx}.webp', rgba, [cv2.IMWRITE_WEBP_QUALITY, 88])
    print(idx, rgba.shape)
