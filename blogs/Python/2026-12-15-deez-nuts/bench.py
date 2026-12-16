"""Fits every posteriordb model that has reference draws, five ways. Writes results/fits.csv."""
import argparse, csv, glob, json, multiprocessing as mp, os, subprocess, time, warnings, zipfile
os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
warnings.filterwarnings("ignore")
import numpy as np
from scipy.stats import wasserstein_distance

HERE = os.path.dirname(os.path.abspath(__file__))
PDB = f"{HERE}/posteriordb"; DB = f"{PDB}/posterior_database"; COMMIT = "91027f9cdd13b7e76283fec3f2898f59d4b83ec4"
OUT = f"{HERE}/results/fits.csv"; LIMIT = 600
NUTS = {"full": (4, 1000), "short": (2, 100), "tiny": (2, 50)}   # chains, warm-up = draws
VARIANTS = (*NUTS, "pathfinder", "variational")
FIELDS = ["posterior", "variant", "seed", "params", "seconds", "w1", "worst_w1", "worst_param", "worst_mean_error", "min_sd_ratio", "max_sd_ratio",
          "divergences", "khat", "badly_off", "error"]
QUIET = dict(show_messages=False)

def fetch():
    if not os.path.isdir(DB):
        git = lambda *a: subprocess.run(["git", *a], check=True)
        git("clone", "--quiet", "--filter=blob:none", "--no-checkout", "https://github.com/stan-dev/posteriordb", PDB)
        git("-C", PDB, "sparse-checkout", "set", "--no-cone", "/posterior_database/posteriors/", "/posterior_database/models/stan/",
            "/posterior_database/data/data/", "/posterior_database/reference_posteriors/draws/draws/")
        git("-C", PDB, "checkout", "--quiet", COMMIT)

def unzip(path):
    with zipfile.ZipFile(path) as z: return json.loads(z.read(z.namelist()[0]))

def reference(name):
    chains = unzip(f"{DB}/reference_posteriors/draws/draws/{name}.json.zip")
    return {k: np.concatenate([np.asarray(c[k], float) for c in chains]) for k in chains[0]}

def load(name):
    import stanli
    info = json.load(open(f"{DB}/posteriors/{name}.json")); data = f"{DB}/data/data/{info['data_name']}.json"
    if not os.path.exists(data):
        tmp = f"{data}.{os.getpid()}"; json.dump(unzip(data + ".zip"), open(tmp, "w")); os.replace(tmp, data)
    return stanli.Model(stan_file=f"{DB}/models/stan/{info['model_name']}.stan", data=data)

def pick(fit, names):
    """Draws of posteriordb-style names such as theta[3] from a fit."""
    out = {}
    for n in names:
        base, _, idx = n.partition("["); v = np.asarray(fit.stan_variable(base), float)
        out[n] = (v[(slice(None), *(int(i) - 1 for i in idx[:-1].split(",")))] if idx else v).reshape(-1)
    return out

def psis(lw):
    """Pareto-smoothed importance weights (Vehtari et al. 2024) and the k-hat diagnostic."""
    lw = lw - lw.max(); S = len(lw); M = int(min(.2 * S, 3 * S ** .5)); o = np.argsort(lw); tail = o[-M:]; cut = lw[o[-M - 1]]
    x = np.exp(lw[tail]) - np.exp(cut)
    if x[0] <= 0: return np.exp(lw) / np.exp(lw).sum(), np.inf
    m = 30 + int(M ** .5); i = np.arange(1, m + 1)                       # Zhang and Stephens (2009)
    b = (1 - np.sqrt(m / (i - .5))) / (3 * x[int(M / 4 + .5) - 1]) + 1 / x[-1]
    k = np.log1p(-b[:, None] * x).mean(1); L = M * (np.log(-b / k) - k - 1); w = np.exp(L - L.max()); b = (b * w).sum() / w.sum()
    k = np.log1p(-b * x).mean(); sigma = -k / b; k = (k * M + 5) / (M + 10)
    lw = lw.copy(); lw[tail] = np.minimum(np.log(np.exp(cut) + sigma * np.expm1(-k * np.log1p(-(np.arange(1, M + 1) - .5) / M)) / k), 0)
    return np.exp(lw) / np.exp(lw).sum(), k

def fit(model, variant, seed, names):
    """Returns draws by parameter, seconds, and diagnostics."""
    t = time.perf_counter(); extra = {}
    if variant in NUTS:
        chains, n = NUTS[variant]
        f = model.sample(seed=seed, chains=chains, warmup=n, samples=n, parallel_chains=1, refresh=0, **QUIET)
        s = time.perf_counter() - t; extra["divergences"] = int(np.sum(f.divergences)); return pick(f, names), s, extra
    if variant == "variational":
        f = model.variational(seed=seed, draws=1000, **QUIET); s = time.perf_counter() - t; return pick(f, names), s, extra
    paths = []
    for i in range(4):
        try: paths.append(model.pathfinder(seed=100 * seed + i, draws=1000, **QUIET))
        except Exception as e: err = e
    if not paths: raise err
    lw = np.concatenate([(np.asarray(p["lp__"]) - np.asarray(p["lp_approx__"])).ravel() for p in paths]); lw[~np.isfinite(lw)] = -np.inf
    w, extra["khat"] = psis(lw); i = np.random.default_rng(seed).choice(len(w), 1000, p=w); s = time.perf_counter() - t
    d = [pick(p, names) for p in paths]; return {n: np.concatenate([x[n] for x in d])[i] for n in names}, s, extra

def grade(draws, ref):
    r = []
    for n, v in ref.items():
        m, sd = v.mean(), v.std(); r.append((wasserstein_distance(draws[n], v) / sd, abs(draws[n].mean() - m) / sd, draws[n].std() / sd, n))
    w, e, q, n = zip(*r); bad = max(e) > 1 or min(q) < .5 or max(q) > 2 or not np.isfinite(sum(w))
    return dict(params=len(r), w1=np.mean(w), worst_w1=max(w), worst_param=n[int(np.argmax(w))], worst_mean_error=max(e), min_sd_ratio=min(q), max_sd_ratio=max(q), badly_off=int(bad))

def job(name, variant, seed, q):
    row = dict(posterior=name, variant=variant, seed=seed)
    try:
        ref = reference(name); m = load(name); d, s, extra = fit(m, variant, seed, list(ref)); row.update(seconds=s, **extra, **grade(d, ref))
    except Exception as e: row.update(badly_off=1, error=repr(e)[:200])
    q.put(row)

def run(task):
    """One fit in its own process, so a crash or a runaway fit costs one row."""
    ctx = mp.get_context("fork"); q = ctx.SimpleQueue(); p = ctx.Process(target=job, args=(*task, q)); p.start(); p.join(LIMIT)
    if p.is_alive(): p.kill(); p.join(); why = f"over {LIMIT} s"
    elif q.empty(): why = f"crashed ({p.exitcode})"
    else: return q.get()
    return dict(posterior=task[0], variant=task[1], seed=task[2], badly_off=1, error=why)

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--only", default=""); a.add_argument("--seeds", type=int, default=10); a.add_argument("--workers", type=int, default=os.cpu_count()); a = a.parse_args()
    from concurrent.futures import ThreadPoolExecutor, as_completed
    fetch(); os.makedirs(f"{HERE}/results", exist_ok=True)
    names = sorted(os.path.basename(f)[:-9] for f in glob.glob(f"{DB}/reference_posteriors/draws/draws/*.json.zip"))
    done = {(r["posterior"], r["variant"], int(r["seed"])) for r in csv.DictReader(open(OUT))} if os.path.exists(OUT) else set()
    todo = [(n, v, s) for s in range(1, a.seeds + 1) for n in names if a.only in n for v in VARIANTS if (n, v, s) not in done]
    print(f"{len(names)} posteriors, {len(todo)} fits to run"); new = not done
    with open(OUT, "a", newline="") as f, ThreadPoolExecutor(a.workers) as pool:
        w = csv.DictWriter(f, FIELDS)
        if new: w.writeheader()
        for i, r in enumerate(as_completed([pool.submit(run, t) for t in todo]), 1):
            r = r.result(); w.writerow({k: f"{v:.5g}" if isinstance(v, float) else v for k, v in r.items()}); f.flush()
            if i % 50 == 0 or "error" in r: print(i, r["posterior"], r["variant"], r["seed"], r.get("error", ""), flush=True)
