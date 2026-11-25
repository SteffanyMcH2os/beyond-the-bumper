# Beyond the Bumper

## Project Overview

Beyond the Bumper examines the association between roadway lighting conditions and pedestrian injury severity in nighttime crashes involving one or more pedestrians in North Carolina between the years 2007 and 2025.

The analysis compares roadways with lighting to roadways without lighting during dark hours, both overall and separately by year and locality.

This project includes an explanatory Jupyter notebook, a repeatable Python command-line pipeline, PostgreSQL queries, and a Tableau dashboard.

## Research Question

Among reported nighttime crashes involving a pedestrian as the primary involved non-motorist, does the percentage of fatal or suspected serious injuries differ between lighted and unlighted roadways?

## Hypotheses
**Null hypothesis (H<sub>0<\sub>):** The proportion of fatal or suspected serious injuries is the same for both lighted and unlighted roadways among reported nighttime crashes involving a pedestrian as the primary non-motorist.  
**Alternative hypothesis (H<sub>1<\sub>):** The proportions are not the same.

The significance level is α = 0.05.

## Key Findings
Among 18,269 eligible pedestrian crash records:  
  
-Lighted roadways: 23.35% involved fatal or suspected serious injuries.  
-Unlighted roadways: 38.70% involved fatal or suspected serious injuries.  
-The difference is 15.35 percentage points (unlighted-lighted).  
-The p-value is 1.546619e-111.  
-The 95% Newcombe confidence interval for this difference was 14.02 - 16.67 percentage points.  


These results describe an association between unlighted roadways and the proportion of fatal or suspected serious injuries in the reported nighttime crashes involving a pedestrian as the primary non-motorist. However, these findings neither establish a causal relationship between roadway lighting conditions and injury severity nor estimate the likelihood of a crash.

The overall Pearson chi-square test produced χ²(1) = 503.62,
p ≈ 1.55 × 10⁻¹¹¹. Therefore, the null hypothesis is rejected in favor of the alternative hypothesis at α = 0.05. There exists evidence of an association between roadway lighting and injury severity, with a higher severe-injury percentage on unlighted roadways.

## Tools

-Python: data cleaning, statistical analysis, and command-line exection  
-PostgreSQL: storage and SQL summaries of cleaned crash records  
-Tableau: dashboard presenting the findings  
-Jupyter Notebook: exploration, methods, and interpretation  

## Project files

| File or folder | Purpose |
|---|---|
| `main.py` | Command-line pipeline |
| `functions.py` | Shared cleaning and statistical analysis functions |
| `database.py` | Optional PostgreSQL loading |
| `notebook_helpers.py` | Notebook charts and exploratory summaries |
| `CrashAnalysis.ipynb` | Analysis, interpretation, and supporting exploration |
| `sql/create_tables.sql` | PostgreSQL table definition |
| `sql/analysis_queries.sql` | SQL summary queries |
| `tableau/` | Dashboard image and link to interactive dashboard on Tableau Public|
| `data/` | Original data source CSV |
| `results/` | Cleaned records and generated statistical summaries |
| `requirements.txt` | Tested direct dependency versions |

## Data and scope of analysis
  
The [North Carolina Department of Transportation Non-Motorist Crash](https://ncdot.maps.arcgis.com/home/item.html?id=d00e97d23146472cb5da78fc3dbc0274) dataset was used for this investigataion. The analysis uses crash years 2007-2025. The data dictionary describing its fields can be found at [Non-Motorist Crash Data Dictionary](https://ncdot.maps.arcgis.com/home/item.html?id=7665a4d160bc41fdbdbc02ead7fe1252#overview).
  
The cleaning process retains records with:  
+ Lighting recorded as `Dark - Lighted Roadway` or `Dark - Roadway Not Lighted`
+ A known primary non-motorist injury outcome in NM_Inj

The cleaned dataset contains 22.322 records across several non-motorist types. The main pedestrian analysis includes 18,269 records.  

Severe injuries include:
+ `K: Killed`
+ `A: Suspected Serious Injury`

Other known outcomes include:
+ `B: Suspected Minor Injury`
+ `C: Possible Injury`
+ `O: No Injury`

`NM_Inj` decribes the primary involved non-motorist's injury outcome.
`NM_Type` describes the primary involved non-motorist type.

The pipeline reads the original CSV from [data/NCDOT_NonMotoristCrashes.csv](data/NCDOT_NonMotoristCrashes.csv>). Users can supply a different input path with --input in the command to make the pipeline reusable for newer non-motorist crash datasets.

## Installation

Python v3.13 was used for this project.
PostGreSQL is required only when using the optional database-loading step.

From the project folder, create a virtual environment.

```powershell
py -3.13 -m venv .venv
```

Install the dependencies using the created environment.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Place the original dataset at [data/NCDOT_NonMotoristCrashes.csv](data/NCDOT_NonMotoristCrashes.csv>) or specify its location using --input when running the pipeline.

### Notebook setup

Open the project folder in VS code and open the analysis notebook. Select the project's .venv as the notebook kernel.

If prompted, install ipykernal.

Run the entire notebook to recreate the analysis.

## Running the Pipeline
  
Run commands from the project folder. Below are some examples that are similar to what is found in the analysis notebook.

### Overall pedestrian comparison
```powershell
.\.venv\Scripts\python.exe main.py --analysis-type overall_summary --output-file results/overall_summary.csv
```

### Yearly comparison by locality
```powershell
.\.venv\Scripts\python.exe main.py --analysis-type yearly_trends --setting-field Locality --output-file results/locality_summary.csv
```

### Yearly rural comparisons
```powershell
.\.venv.Scripts.python.exe --analysis-type yearly_trends --setting-field Locality --setting-values "Rural (<30% Developed)" --output-file results.rural_summary.csv
```

### Pipeline arguments

Use --nm-type to select another non-motorist type, such as Bicyclist.  
Use --input to specify a different CSV data source.  
  
The --output-file argument is required with existing output files of the same name overwritten.

To view all available options, run the following command.

```powershell
.\.venv\Scripts\python.exe main.py --help
```
  
Each run of the pipeline exports the full cleaned dataset and the selected summary. 

## PostgreSQL setup and loading

PostgreSQL stores the cleaned crash records for SQL queries. Since database loading is optional, the analysis and CSV exports can run without a database connection.

### Initial Setup

1. Create a PostgreSQL database named `nc_crash_analysis`.
2. Connect to that database in pgAdmin.
3. Run `sql/create_tables.sql` in the Query Tool to create `public.cleaned_crashes`.

The table includes an automatically generated `record_id` with the pipeline supplying the remaining columns.

### Connection Settings

In the powershell terminal, run the commands below.

```powershell
$env:PGHOST = "localhost"
$env:PGPORT = "5433"
$env:PGDATABASE = "nc_crash_analysis"
$env:PGUSER = "postgres"
```

Replace the host, port, and username with your own values. The password will be requested in the terminal.

### Load the cleaned records

Add `--load-db` to a pipeline command.

```powershell
.\.venv\Scripts\python.exe main.py --analysis-type overall_summary --output-file results/overall_summary.csv --load-db
```

Enter your PostgreSQL password when prompted. The password is not displayed or stored.

Each database load replaces all records in `public.cleaned_crashes` with the full cleaned dataset.

The replacement is committed only if loading and the row-count check succeed. Otherwise, the database changes are rolled back.

### Verify and query the data

Run the following in pgAdmin.

```sql
SELECT COUNT(*) AS total_records
FROM public.cleaned_crashes;
```

The dataset used for this project produces 22,322 cleaned records while updated source data may produce a different count.

Queries can be found in `sql/analysis_queries.sql` that summarize pedestrian injury severity overall, by locality, and by year and locality. Confidence intervals and hypothesis tests are calculated in the Python scripts.

## Tableau Dashboard

![Beyond the Bumper Dashboard](<Tableau/Beyond the Bumper.png>)

[Explore the interactive dashboard on Tableau Public](https://public.tableau.com/app/profile/steffany.bradmon.mcwaters/viz/BeyondTheBumper/BeyondtheBumper)

## Methods and limitations

### Statistical methods
Injury outcomes are groups as severe (fatal or suspected serious injury) or other known outcomes (minor injury, possible injury, or no injury).

For each comparison, the analysis includes:
+ Record counts and severe-injury percentages for each lighting group
+ The percentage-point difference, calculated as unlighted minus lighted
+ A 95% Newcombe confidence interval for that difference
+ A two-sided hypothesis test using a significance level or 0.05

Pearson's chi-square test is used without continuity correction when all expected cell counts are at least five. Fisher's exact test is used when any expected cell count is below five.