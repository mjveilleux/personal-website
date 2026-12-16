"""Reads posteriordb. All downloading and file access for models and data lives here."""

import json
import os
import subprocess
import zipfile
from pathlib import Path
from typing import Any

import numpy as np

from posterior_approximations.contracts import ParameterDraws

REPOSITORY = "https://github.com/stan-dev/posteriordb"
COMMIT = "91027f9cdd13b7e76283fec3f2898f59d4b83ec4"
FOLDERS = (
    "/posterior_database/posteriors/",
    "/posterior_database/models/stan/",
    "/posterior_database/data/data/",
    "/posterior_database/reference_posteriors/draws/draws/",
    "/posterior_database/reference_posteriors/draws/info/",
)


def fetch(checkout: Path) -> Path:
    """Download the pinned version once. Returns the database folder."""
    database = checkout / "posterior_database"
    if not database.is_dir():
        subprocess.run(["git", "clone", "--quiet", "--filter=blob:none", "--no-checkout", REPOSITORY, checkout], check=True)
        subprocess.run(["git", "-C", checkout, "sparse-checkout", "set", "--no-cone", *FOLDERS], check=True)
        subprocess.run(["git", "-C", checkout, "checkout", "--quiet", COMMIT], check=True)
    return database


def read_zipped_json(path: Path) -> Any:
    with zipfile.ZipFile(path) as archive:
        return json.loads(archive.read(archive.namelist()[0]))


def list_posteriors_with_reference(database: Path) -> list[str]:
    folder = database / "reference_posteriors" / "draws" / "draws"
    return sorted(path.name.removesuffix(".json.zip") for path in folder.glob("*.json.zip"))


def read_reference(database: Path, posterior_name: str) -> ParameterDraws:
    """10,000 reference draws per parameter, chains joined."""
    chains = read_zipped_json(database / "reference_posteriors" / "draws" / "draws" / f"{posterior_name}.json.zip")
    return {name: np.concatenate([np.asarray(chain[name], dtype=float) for chain in chains]) for name in chains[0]}


def read_reference_settings(database: Path, posterior_name: str) -> dict[str, Any]:
    """The sampler settings posteriordb used for its reference draws."""
    info = json.loads((database / "reference_posteriors" / "draws" / "info" / f"{posterior_name}.info.json").read_text())
    return info["inference"]["method_arguments"]


def unpack_data(database: Path, data_name: str) -> Path:
    data_file = database / "data" / "data" / f"{data_name}.json"
    if not data_file.exists():
        partial = data_file.with_suffix(f".{os.getpid()}.partial")
        partial.write_text(json.dumps(read_zipped_json(data_file.with_suffix(".json.zip"))))
        partial.replace(data_file)                   # atomic, so parallel workers never read half a file
    return data_file


def load_model(database: Path, posterior_name: str) -> Any:
    import stanli                                    # imported late: each fit runs in its own process

    posterior = json.loads((database / "posteriors" / f"{posterior_name}.json").read_text())
    program = database / "models" / "stan" / f"{posterior['model_name']}.stan"
    return stanli.Model(stan_file=str(program), data=str(unpack_data(database, posterior["data_name"])))
