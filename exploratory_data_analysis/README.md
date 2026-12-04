# Exploratory Data Analysis

This folder contains standalone Python scripts used to inspect and validate the
Brazilian E-Commerce Public Dataset by Olist for PolyDB-Benchmark.

## Requirements

Activate the project's Conda environment and install the project's dependencies.
The scripts use pandas.

## Run from the project root

```powershell
python exploratory\_data\_analysis/01\_inspect\_dataset.py
python exploratory\_data\_analysis/02\_validate\_primary\_foreign\_keys.py
python exploratory\_data\_analysis/03\_analyze\_review\_id\_duplicates.py
python exploratory\_data\_analysis/04\_analyze\_review\_id\_frequency.py
python exploratory\_data\_analysis/05\_validate\_review\_composite\_key.py
python exploratory\_data\_analysis/06\_validate\_categories\_and\_geolocation.py
```

## Important data-preservation note

These scripts are read-only. They do not modify the original CSV files or remove
duplicate records. They are standalone, reproducible versions of the analyses
performed during project exploration.

Some scripts are reconstructed from the commands and results recorded during
the project workflow; they are organized versions, not necessarily byte-for-byte
copies of the original interactive commands.

