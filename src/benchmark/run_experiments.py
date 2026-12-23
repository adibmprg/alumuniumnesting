import core, json, csv, os, sys, time
SP = [0.2, 1.0, 2.0, 3.0, 5.0]
SEEDS = [1, 2]
OUT = 'results/runs.csv'; PLO = 'results/placements.json'
rows = []; plc = {}
if os.path.exists(OUT):
    rows = [dict(r) for r in csv.DictReader(open(OUT))]
    plc = json.load(open(PLO))
    rows = [r for r in rows if r['inst'] != 'g7']
    plc = {k: v for k, v in plc.items() if '|g7|' not in k}
def done(method, key, sp, seed, cont):
    return f"{method}|{key}|{sp}|{seed}|{'free' if cont else '90'}" in plc
def add(method, key, sp, seed, inst, pl, L, dt, cont=False):
    sh = core.shapes_from_placements(inst, pl)
    v = core.validate(sh, inst['W'], L, sp)
    m = core.metrics(inst, sh, L, sp)
    cl, ncl = core.common_line(sh, sp)
    r = dict(method=method, inst=key, sp=sp, seed=seed, rot='free' if cont else '90', time_s=round(dt, 2),
             valid=v['ok'], minsep=round(v['minsep'], 3), cl_len=cl, cl_pairs=ncl, **m)
    rows.append(r); plc[f"{method}|{key}|{sp}|{seed}|{r['rot']}"] = dict(L=L, pl=pl)
    with open(OUT, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    json.dump(plc, open(PLO, 'w'))
    print(method, key, sp, seed, r['rot'], 'L=%.0f util=%.3f valid=%s' % (L, r['util_strip'], r['valid']), flush=True)
t0 = time.time()
for key in core.CAT:
    inst = core.load(key)
    for sp in SP:
        if done('BB-manual', key, sp, 0, False): continue
        pl, L = core.run_bbcol(inst, sp); add('BB-manual', key, sp, 0, inst, pl, L, 0.0)
for key in core.CAT:
    inst = core.load(key)
    for sp in SP:
        for sd in SEEDS:
            if done('sparrow-2s', key, sp, sd, False): continue
            pl, L, dt = core.run_sparrow(inst, sp, 2, sd); add('sparrow-2s', key, sp, sd, inst, pl, L, dt)
for key in core.CAT:
    inst = core.load(key)
    for sp in SP:
        for sd in SEEDS:
            if done('sparrow-15s', key, sp, sd, False): continue
            pl, L, dt = core.run_sparrow(inst, sp, 15, sd); add('sparrow-15s', key, sp, sd, inst, pl, L, dt)
for key in core.CAT:
    inst = core.load(key, cont=True)
    for sp in [1.0]:
        for sd in SEEDS:
            if done('sparrow-15s', key, sp, sd, True): continue
            pl, L, dt = core.run_sparrow(inst, sp, 15, sd); add('sparrow-15s', key, sp, sd, inst, pl, L, dt, cont=True)
print('DONE', time.time()-t0, flush=True)
