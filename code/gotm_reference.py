"""Write regional inputs and run GOTM.
Based on the official CVMix-KPP case: https://gotm.net/cases/entrainment/
"""

from pathlib import Path
import re
import subprocess

import numpy as np
import pandas as pd
import yaml

# The configuration template is beside this Python file.
GOTM_CONFIG = Path(__file__).with_name("gotm.yaml")
GOTM_EXECUTABLE = "/home/owner/.cache/regional-kpp-official-code/build/gotm"
OUTPUT_FIELDS = ["u", "v", "temp", "salt", "temp_p", "salt_p", "h", "num",
                 "tx", "ty", "heat", "I_0", "precip", "cvmix_zsbl"]


def write_inputs(column, folder):
    """Write one location's profiles [layer] and forcing [timestep] for GOTM."""
    folder = Path(folder)
    folder.mkdir(parents=True)
    dt = float(column.attrs["dt_seconds"])
    time = pd.DatetimeIndex(column["time"].values)
    # Forcing timestamps mark step ends, so the run starts one step earlier.
    start, stop = time[0] - pd.Timedelta(seconds=dt), time[-1]
    depth = column["depth_center"].values
    thickness = column["layer_thickness"].values

    # Write the grid and initial profiles.
    np.savetxt(folder / "grid.dat", thickness, fmt="%.16g",
               header=str(len(thickness)), comments="")

    header = f"{start:%Y-%m-%d %H:%M:%S} {len(depth)} 1"
    for variable, filename in [("temperature_initial", "temperature.dat"),
                               ("salinity_initial", "salinity.dat")]:
        # GOTM reads negative depths from bottom to surface.
        profile = np.column_stack((-depth, column[variable].values))[::-1, :]
        np.savetxt(folder / filename, profile, fmt=("%.12g", "%.16g"),
                   header=header, comments="")

    # Write surface forcing in the column order used by gotm.yaml.
    names = ["tau_x", "tau_y", "shortwave_heat", "non_solar_heat", "freshwater_flux"]
    values = np.column_stack([column[name].values for name in names])
    # Repeat the endpoint values to cover GOTM's input interpolation at both ends.
    dates = time.insert(0, start).append(pd.DatetimeIndex([stop + pd.Timedelta(seconds=dt)]))
    forcing = pd.DataFrame(
        np.vstack([values[0, :], values, values[-1, :]]), index=dates, columns=names,
    )
    forcing.to_csv(folder / "forcing.dat", sep="\t", header=False,
                   date_format="%Y-%m-%d %H:%M:%S", float_format="%.15g", lineterminator="\n")

    # Fill this location's coordinates, dates and grid size into the shared template.
    config = yaml.safe_load(GOTM_CONFIG.read_text())
    config["location"].update(latitude=float(column["latitude"]),
                              longitude=float(column["longitude"]),
                              depth=float(column["depth_interface"][-1]))
    config["time"].update(start=str(start), stop=str(stop), dt=dt)
    config["grid"]["nlev"] = len(thickness)
    # GOTM's YAML reader expects dates and 'off' without quotes.
    text = re.sub(r": '([^'\n]*)'$", r": \1",
                  yaml.safe_dump(config, sort_keys=False), flags=re.MULTILINE)
    (folder / "gotm.yaml").write_text(text, encoding="utf-8", newline="\n")


def run_gotm(folder):
    """Run one water column through WSL and return its reference.nc path.
        cd /mnt/c/projects/regional-kpp-official/data/processed/gotm/reference_201611/column_lat000_lon000
        /home/owner/.cache/regional-kpp-official-code/build/gotm gotm.yaml"""
    folder = Path(folder).resolve()
    command = [
        "wsl", "-d", "Ubuntu",
        "--cd", str(folder),  # Enter this column's folder.
        "--exec", GOTM_EXECUTABLE, "gotm.yaml",  # Run GOTM with its configuration.
    ]

    print(f"Running {folder.name}", flush=True)
    with (folder / "gotm.log").open("w", encoding="utf-8") as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    return folder / "reference.nc"


def run_region(model_inputs, output_folder):
    """Run every location. Use a new output folder for each experiment."""
    output_folder = Path(output_folder)
    reference_files = []
    for i in range(model_inputs.sizes["latitude"]):
        for j in range(model_inputs.sizes["longitude"]):
            # One location retains its full depth profiles and forcing time series.
            column = model_inputs.isel(latitude=i, longitude=j)
            folder = output_folder / f"column_lat{i:03d}_lon{j:03d}"
            write_inputs(column, folder)
            reference_files.append(run_gotm(folder))
    return reference_files
