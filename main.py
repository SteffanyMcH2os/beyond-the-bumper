import argparse
from pathlib import Path
import pandas as pd
from functions import (
    clean_dataset,
    overall_comparison,
    analyze_year,
    filter_crashes
)
from database import load_cleaned_crashes

def main():
    '''
    Run the crash analysis pipeline using command-line arguments.
    
    Load and clean the crash dataset, calculate the selected statistical
    summary, and export the cleaned dataset and summary results to CSV files. 

    Overall commparisons are calculated for the entire dataset or a subset of
    the data filtered by the specified setting field and values. Yearly
    comparisons are calculated for each year in the dataset, grouped by the
    specified setting field.

    When --load-db is provided, PostgreSQL database records are replaced with 
    the full cleaned dataset.
    '''

    project_dir = Path(__file__).resolve().parent

    parser = argparse.ArgumentParser(
        description="Compare nighttime injury severity by roadway lighting for non-motorist crashes in North Carolina.")

    parser.add_argument(
        "--input",
        type=Path,
        default=str(project_dir / "data" / "NCDOT_NonMotoristCrashes.csv"),
        help="Path to the input CSV file containing non-motorist crash data."
    )

    parser.add_argument(
        "--nm-type",
        default="Pedestrian",
        help="Type of non-motorist crash to analyze (e.g., 'Pedestrian', 'Bicyclist')."
    )

    parser.add_argument(
        "--analysis-type",
        choices=["overall_summary", "yearly_trends"],
        default="overall_summary",
        help="Run an overall comparison or yearly comparisons by setting."
    )

    parser.add_argument(
        "--setting-field",
        default="Locality",
        help="Setting column for yearly grouping or option overall filtering," \
        "such as 'Locality', 'UrbanRural', or 'County'."
    )

    parser.add_argument(
        "--setting-values",
        nargs="+",
        default=None,
        help=(
            "Exact setting values for filtering, separated by spaces. "
            "Quote values with spaces such as 'Rural (<30% Developed)'. "
            "If not provided, all nonmissing values are included."
            "Overall analysis applies no setting filter."
        )
    )
    
    parser.add_argument(
        "--output-file",
        type=Path,
        required=True,
        help="Required output CSV path. An existing file will be replaced."
    )

    parser.add_argument(
        "--cleaned-output",
        type=Path,
        default = project_dir / "results" / "cleaned_data.csv",
        help="Output CSV path for cleaned data. An existing file will be replaced."
    )

    parser.add_argument(
        "--load-db",
        action="store_true",
        help="Replace records in PostgreSQL table public.cleaned_crashes with" \
        "the full cleaned dataset."
    )

    args = parser.parse_args()

    crashes_df = pd.read_csv(args.input, low_memory=False)

    cleaned_data = clean_dataset(crashes_df)

    if args.analysis_type == "yearly_trends":
        print(f"Analyzing yearly trends for {args.nm_type} crashes by {args.setting_field}")
        summary = analyze_year(
            df=cleaned_data,
            nm_type=args.nm_type,
            setting_field=args.setting_field,
            setting_values=args.setting_values
        )
    else:
        data_subset = cleaned_data
        if args.setting_values is not None:
            data_subset = filter_crashes(
                df = cleaned_data,
                filters = {args.setting_field: args.setting_values}
            )
        print(f"Performing overall summary for {args.nm_type} crashes")
       
        summary = overall_comparison(
            df=data_subset,
            nm_type=args.nm_type
        )

    # Export all cleaned records for PostGreSQL and Tableau
    args.cleaned_output.parent.mkdir(parents=True, exist_ok=True)
    cleaned_data.to_csv(args.cleaned_output, index=False)

    print(f'Cleaned rows: {len(cleaned_data):,}')
    print(f"Cleaned data saved to: {args.cleaned_output.resolve()}")

    args.output_file.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.output_file, index=False)

    # Refresh PostgreSQL database only when --load-db flag is provided
    if args.load_db:
        loaded_rows = load_cleaned_crashes(cleaned_data)
        print(f"Loaded {loaded_rows:,} records into PostgreSQL cleaned_crashes table.")

    print(summary.to_string(index=False))
    print(f"\nSummary rows: {len(summary)}")
    print(f"Results saved to: {args.output_file.resolve()}")

if __name__ == "__main__":
    main()
