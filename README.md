# Learning KPP momentum mixing for wind-driven ocean currents

This project tests whether a neural network can learn KPP momentum mixing and reproduce wind-driven ocean currents. GOTM with CVMix-KPP generates the reference simulations. I first check a PyTorch momentum solver using GOTM's saved mixing, then replace that mixing with the network's predictions. The hybrid advances the currents while taking temperature and salinity from the reference.

The experiment uses independent water columns in the northeast Pacific (45–50°N, 150–145°W), with 60 layers over the upper 500 m. Training, validation and testing use November 2016, 2017 and 2018, respectively.

## How to run

The current setup runs Python on Windows and GOTM in **WSL Ubuntu**.

**1. Install the Python packages.** After cloning this repository, open Git Bash in the project folder:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r code/requirements.txt
```

**2. Build GOTM.** In WSL Ubuntu, install Git, CMake, Make, gfortran and NetCDF-Fortran, then run the setup script from the project folder. For example:

```bash
sudo apt update
sudo apt install git cmake make gfortran libnetcdff-dev
cd /mnt/c/projects/regional-kpp-official
bash code/setup.sh
```

The script downloads a fixed version of GOTM and its dependencies, including CVMix, and compiles the executable. Set `GOTM_EXECUTABLE` in `code/gotm_reference.py` to the executable path printed by the script.

**3. Set up data access.** In your Windows Python environment, run `copernicusmarine login` for the GLORYS download ([login instructions](https://help.marine.copernicus.eu/en/articles/8185007-copernicus-marine-toolbox-credentials-configuration)). For ERA5, follow the [CDS API setup](https://cds.climate.copernicus.eu/how-to-api) and accept the dataset's terms. The notebook downloads the requested data and skips raw files already present.

**4. Run the notebook.** Back in Git Bash with the Python environment active:

```bash
jupyter lab notebooks/KPP_official.ipynb
```

Set `PROJECT` near the top of the notebook to your local project folder, then run the cells in order:

1. Download GLORYS initial profiles and ERA5 forcing, and generate the GOTM reference.
2. Check the PyTorch momentum solver against GOTM.
3. Train the network to predict mixing.
4. Run the hybrid and compare its currents with the reference.

Downloads go into `data/raw/`; GOTM results and model weights go into `data/processed/`. Data are not included in this repository. To generate another set of GOTM results, choose a new output folder in the reference-generation cell.

## GOTM source

The build uses unmodified [GOTM source](https://github.com/gotm-model/code/tree/771b3b5a36c10cbcf4fc3a5d5225d0f64a9c8159). The configuration in `code/gotm.yaml` is adapted from the GOTM team's [CVMix-KPP example](https://github.com/gotm-model/cases/blob/caa8a1d67da4d0bfa7ad7e50b5a1b409c935b0aa/entrainment/gotm_cvmix.yaml), with this experiment's grid, initial profiles, forcing and boundary settings.
