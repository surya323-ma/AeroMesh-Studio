"""Stage 4b: clean the raw dense cloud, detect ground + building, export camera poses.

Inputs : reconstruction/dense_raw.pkl, reconstruction/sfm_<F0>.pkl, reconstruction/frames/meta.json
Outputs: dense_clean.pkl (pts, rgb), ground.pkl (up_normal, offset), slab_centre.pkl, slab_rad.pkl,
         camera_poses/cameras.json
"""
import json, os, pickle
import numpy as np
from scipy.spatial import cKDTree

F0 = os.environ.get('F0', '1050')
S = pickle.load(open(f'reconstruction/sfm_{F0}.pkl', 'rb'))
pts, cols = pickle.load(open('reconstruction/dense_raw.pkl', 'rb'))
R, T, f, files = S['R'], S['T'], S['f'], S['files']
cams = sorted(R)
rng = np.random.default_rng(0)
print('raw', len(pts), flush=True)

# 1) trim extreme tails, 2) voxel-average, 3) statistical outlier removal
lo, hi = np.percentile(pts, 0.5, axis=0), np.percentile(pts, 99.5, axis=0)
k = np.all((pts >= lo) & (pts <= hi), 1)
pts, cols = pts[k], cols[k]
diag = float(np.linalg.norm(hi - lo))
vox = diag / 600.0
key = np.floor((pts - pts.min(0)) / vox).astype(np.int64)
_, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
inv = inv.ravel()
P = np.zeros((len(cnt), 3)); C = np.zeros((len(cnt), 3))
for d in range(3):
    P[:, d] = np.bincount(inv, pts[:, d]) / cnt
    C[:, d] = np.bincount(inv, cols[:, d]) / cnt
dist, _ = cKDTree(P).query(P, k=17)
md = dist[:, 1:].mean(1)
keep = md < md.mean() + 2.0 * md.std()
P, C = P[keep], C[keep]
print('clean', len(P), flush=True)
pickle.dump((P, C), open('reconstruction/dense_clean.pkl', 'wb'))

# Up direction from cameras (OpenCV camera y axis points down)
up = -np.mean([R[c][1] for c in cams], axis=0); up /= np.linalg.norm(up)

# 4) ground plane: RANSAC on the lowest part of the cloud, normal within 25 deg of `up`
h = P @ up
low = P[h < np.percentile(h, 35)]
tol = 0.01 * diag; best, bn = 0, None
for _ in range(3000):
    a, b, c = low[rng.choice(len(low), 3, replace=False)]
    n = np.cross(b - a, c - a); L = np.linalg.norm(n)
    if L < 1e-9: continue
    n /= L
    if n @ up < 0: n = -n
    if n @ up < np.cos(np.radians(25)): continue
    inl = int((np.abs((low - a) @ n) < tol).sum())
    if inl > best: best, bn = inl, (n, float(n @ a))
if bn is None:
    n, d = up, float(np.percentile(h, 3))
else:
    n, d = bn
print('ground inliers', best, 'normal', np.round(n, 3), flush=True)
pickle.dump((n, d), open('reconstruction/ground.pkl', 'wb'))

# 5) building slab: points well above the ground -> centre + half-extent
hh = P @ n - d
core = P[hh > 0.15 * np.percentile(hh, 97)]
if len(core) < 500: core = P
cen = np.median(core, axis=0)
q1, q2 = np.percentile(core, 2.5, axis=0), np.percentile(core, 97.5, axis=0)
rad = np.maximum(0.55 * (q2 - q1), 0.02 * diag)
pickle.dump(cen, open('reconstruction/slab_centre.pkl', 'wb'))
pickle.dump(rad, open('reconstruction/slab_rad.pkl', 'wb'))
print('slab centre', np.round(cen, 2), 'half-extent', np.round(rad, 2), flush=True)

# 6) camera poses export
meta = json.load(open('reconstruction/frames/meta.json'))
os.makedirs('reconstruction/camera_poses', exist_ok=True)
json.dump(dict(focal_px_assumed=f, image_size=[1600, 900], cameras=[dict(
    image=os.path.basename(files[c]), video_frame=meta[c][1],
    R_world_to_cam=np.asarray(R[c]).tolist(), t=np.asarray(T[c]).ravel().tolist(),
    centre=(-R[c].T @ T[c]).ravel().tolist()) for c in cams]),
    open('reconstruction/camera_poses/cameras.json', 'w'), indent=1)
print('wrote cameras.json', flush=True)
