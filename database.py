from getpass import getpass
import psycopg
from psycopg import sql
import pandas as pd

def load_cleaned_crashes(df):
    '''
    Replace public.cleaned_crashes with the supplied cleaned records.

    :param df: Nonempty cleaned dataframe whose column names match the
    database table, excluding the generated record_id column
    :return: Number of loaded records


    Connection settings are read from PostgreSQL environment variables.
    The password is requested without displaying it in the terminal.
    
    Existing records are removed and record_id numbering is restarted. Pandas
    missing values are converted to NULL.

    Replacement and row-count verification occur in one transaction with 
    changes committed on success and rolled back on failure.
    '''

    if df.empty:
        raise ValueError("The provided DataFrame is empty. No records to insert into the database.")

    # Quote column names to preserve case sensitivity and handle special characters
    columns = sql.SQL(', ').join(
        sql.Identifier(column) for column in df.columns
        )

    copy_statement = sql.SQL(
        "COPY public.cleaned_crashes ({}) FROM STDIN"
         ).format(columns)

    password = getpass("Enter PostgreSQL password: ")

    # Commit on success, rollback on error
    with psycopg.connect(
        password=password,
        connect_timeout=10
        ) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "TRUNCATE TABLE public.cleaned_crashes RESTART IDENTITY"
            )

            # Load records, converting NaN to NULL for PostgreSQL compatibility
            with cur.copy(copy_statement) as copy:
                for row in df.itertuples(index=False, name=None):
                    copy.write_row(
                        tuple(None if pd.isna(x) else x for x in row)
                        )

            cur.execute(
                "SELECT COUNT(*) FROM public.cleaned_crashes"
                )
            loaded_count = cur.fetchone()[0]

            if loaded_count != len(df):
                raise ValueError(
                    f"Mismatch in record count: {loaded_count} records loaded, "
                    f"but {len(df)} records were provided."
                )
    return loaded_count        