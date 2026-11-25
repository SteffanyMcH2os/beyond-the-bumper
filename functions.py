import pandas as pd
import numpy as np
from scipy.stats import chi2_contingency, fisher_exact
from statsmodels.stats.proportion import confint_proportions_2indep

#%%
def clean_dataset(df):
    '''
    Cleans the dataset by removing records and fields unnecessary for the analysis
    :param df: dataframe to be cleaned
    :return: cleaned dataframe
    '''
    # LightCond to keep in the cleaned dataset
    LightCond_to_keep = ['Dark - Roadway Not Lighted', 'Dark - Lighted Roadway']
    # Known non-motorist injury outcomes to keep in the cleaned dataset
    NM_Inj_to_keep = [
        'B: Suspected Minor Injury',
        'C: Possible Injury',
        'A: Suspected Serious Injury',
        'O: No Injury',
        'K: Killed'
    ]
    # Columns to drop from the dataset
    columns_to_drop = [
        'NM_Addl', 'Mlpst_Date',
        'AmbulanceR', 'GIS_Milepost',
        'NM_NumTot', 'NM_NumK',
        'NM_NumA', 'NM_NumB',
        'NM_NumC', 'NM_NumO',
        'NM_NumU', 'CoordSrcID',
        'GIS_Route', 'MPORPO_Date',
        'Division'
    ]
    # Drop unnecessary columns
    cleaned_df = df.drop(columns_to_drop, axis=1)
    # Standardize mistyped county labels found during data exploration
    cleaned_df['County'] = cleaned_df['County'].replace({
        'Mcdowell': 'McDowell',
        'Charlotte': 'Mecklenburg'
    })
    # Drop records with non-dark lighting conditions
    cleaned_df = cleaned_df[cleaned_df['LightCond'].isin(LightCond_to_keep)].copy()
    # Retain records with known non-motorist injury outcomes
    cleaned_df = cleaned_df[cleaned_df['NM_Inj'].isin(NM_Inj_to_keep)].copy()
    # Convert CrashYear to datetime type
    cleaned_df['CrashDate'] = pd.to_datetime(
        cleaned_df['CrashDate'],
        format='%m/%d/%Y',
        errors = 'coerce'
    )

    # Convert CrashAlcoh, HitRun, and Workzone to Boolean type
    yes_no = {'Yes': True, 'No': False}
    for column in ['CrashAlcoh', 'HitRun', 'Workzone']:
        cleaned_df[column] = (cleaned_df[column]
                              .map(yes_no)
                              .astype('boolean')
                              )

    # Convert DrvrAge and NM_Age to int type
    # Unknown or Not coded values will be <NA>
    for column in ['DrvrAge', 'NM_Age']:
        age_text = cleaned_df[column].astype('string').str.strip()
        cleaned_df[column] = pd.to_numeric(
            age_text,
            errors='coerce'             
        ).astype('Int64')
                              
    return cleaned_df


#%%
# Function for filtering by non-motorist type
def filter_by_nm_type(df, nm_type):
    '''
    Select crashes with the specified primary non-motorist type

    :param df: crash dataframe containing an NM_Type column
    :param nm_type: Exact value to match in 'NM_Type' column
        ('Pedestrian', 'Bicyclist', 'Scooter - powered',
          'Wheelchair', 'Scooter - unpowered', 'Other',
       'Other Cyclist', 'Skateboard')
    :return: A copy of the rows that match the selected non-motorist type
    '''
    return df.loc[df['NM_Type'].eq(nm_type)].copy()


def filter_crashes(df, filters=None):
    '''
    Filter crash records using the specified columns and allowed values

    :param df: DataFrame containing crash records
    :param filters: Optional dictionary mapping column names to allowed values. Each value may be a single value or
    a list, tuple, or set. For example, {'County': ['Onslow', 'Wake'], 'CrashMonth': 'June'}
    :return: Copy of the dataframe containing records that match all supplied filters. Returns a copy of all records
    if no filters are provided.
    :raises ValueError: If a specified column does not exist in the dataframe.
    '''
    filtered_df = df.copy()
    for column, values in (filters or {}).items():
        if column not in df.columns:
            raise ValueError(f'Unknown column: {column}')
        if not isinstance(values, (list, tuple, set)):
            values = [values]
        filtered_df = filtered_df.loc[
            filtered_df[column].isin(values)
        ]

    return filtered_df



#%%
def create_table(df, nm_type, group_fields):
    '''
    Count crashes by two fields for a selected primary motorist type

    :param df: Crash dataframe containing NM_Type and grouping fields.
    :param nm_type: Exactvalue from NM_Type
        ('Pedestrian', 'Bicyclist', 'Scooter - powered',
          'Wheelchair', 'Scooter - unpowered', 'Other',
       'Other Cyclist', 'Skateboard')
    :param group_fields: Two column names in row-then-column order,
    ex ['LightCond', 'NM_Type']
    :return: Dataframe of record counts, with the first grouping field as rows
     and the second as columns. Missing grouping values appear as separate 
     groups and combinations with no matching records have a count of zero
    '''
    
    nm_df = filter_by_nm_type(df, nm_type)
    grouped_table = nm_df.groupby(
        group_fields,
        dropna=False
    ).size().unstack(fill_value=0)
    return grouped_table


#%%
def analyze_year(df, nm_type, setting_field, setting_values=None):
    '''
    Compare nighttime injury severity on lighted and unlighted roads separately for each selected setting and
    crash year.

    :param df: dataframe containing crash records. May be filtered by county, locality, or other fields before calling
    this function
    :param nm_type: value from NM_Type
        ('Pedestrian', 'Bicyclist', 'Scooter - powered',
          'Wheelchair', 'Scooter - unpowered', 'Other',
       'Other Cyclist', 'Skateboard')
    :param setting_field: Column defining the settings to analyze, such as Locality, Workzone, or County
    :param setting_values: Values to analyze separately within setting_field. Accepts a single value or a list,
    tuple, or set. If None, uses all nonmissing values present in the supplied dataframe
    :return: Dataframe with one row per selected setting and year containing counts,severe-injury percentages,
    differences, Newcombe 95% confidence limits, and hypothesis-test results

    Severe injury includes fatal and suspected serious injuries recorded in NM_Inj for primary non-motorist. Other
    known outcomes include minor injury, possible injury, and no injury.

    Only dark/lighted and dark/unlighted roadway records are included.
    Unknown injury outcomes are excluded.

    Fisher's exact test is used when any expected count is below 5. Otherwise, Pearson's chi-square test is used
    without continuity correction. Testing is skipped when any row or column total is zero. Unavailable numeric results
    are recorded as NaN.
    '''

    required_columns = [
        'CrashYear',
        'NM_Type',
        'LightCond',
        'NM_Inj',
        setting_field
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(f'Missing required columns: {missing_columns}')

    if setting_field in ['CrashYear', 'NM_Type', 'LightCond', 'NM_Inj']:
        raise ValueError(
            'Choose a setting field separate from year, non-motorist type, '
            'lighting, and injury severity.'
        )

    if nm_type not in df['NM_Type'].dropna().unique():
        raise ValueError(f'Non-motorist type not found: {nm_type}')

    available_settings = df[setting_field].dropna().unique().tolist()

    if setting_values is None:
        setting_values = available_settings
    elif isinstance(setting_values, (list, tuple, set)):
        setting_values = list(setting_values)
    else:
        setting_values = [setting_values]

    if not setting_values:
        raise ValueError('No setting values available or selected.')

    invalid_settings = [
        value for value in setting_values
        if value not in available_settings
    ]

    if invalid_settings:
        raise ValueError(f'Values not found in {setting_field}: {invalid_settings}')

    setting_values = list(dict.fromkeys(setting_values))

    years = sorted(df['CrashYear'].dropna().unique())

    if not years:
        raise ValueError('No years available.')

    lighting_conditions = [
        'Dark - Lighted Roadway',
        'Dark - Roadway Not Lighted',
    ]

    severe_values = [
        'K: Killed',
        'A: Suspected Serious Injury'
    ]

    other_values = [
        'B: Suspected Minor Injury',
        'C: Possible Injury',
        'O: No Injury'
    ]

    yearly_results = []

    for setting in setting_values:
        setting_df = filter_crashes(
            df,
            filters = {setting_field: [setting]}
        )

        for year in years:
            year_df = filter_crashes(
                setting_df,
                filters = {'CrashYear': [year]}
            )

            injury_counts = create_table(
                year_df,
                nm_type,
                ['LightCond', 'NM_Inj']
            )

            nighttime = injury_counts.reindex(
                index = lighting_conditions,
                columns = severe_values + other_values,
                fill_value = 0
            )

            lighting_test_table = pd.DataFrame({
                'Fatal or suspected serious': nighttime[
                    severe_values
                ].sum(axis=1),
                'Other known outcomes': nighttime[
                    other_values
                ].sum(axis=1)
            })

            lighted = lighting_test_table.loc[lighting_conditions[0]]
            unlighted = lighting_test_table.loc[lighting_conditions[1]]

            n_lighted = int(lighted.sum())
            n_unlighted = int(unlighted.sum())

            severe_lighted = int(lighted['Fatal or suspected serious'])
            severe_unlighted = int(unlighted['Fatal or suspected serious'])

            p_lighted = (
                severe_lighted/n_lighted
                if n_lighted > 0 else np.nan
            )
            p_unlighted = (
                severe_unlighted/n_unlighted
                if n_unlighted > 0 else np.nan
            )

            difference = p_unlighted - p_lighted

            lower_ci = np.nan
            upper_ci = np.nan
            chi2_stat = np.nan
            p_value = np.nan
            dof = np.nan
            test_method = 'Not calculated'
            min_expected = np.nan
            status = 'Missing lighting group'

            if n_lighted > 0 and n_unlighted > 0:
                lower_ci, upper_ci = confint_proportions_2indep(
                    count1=severe_unlighted,
                    count2=severe_lighted,
                    nobs1=n_unlighted,
                    nobs2=n_lighted,
                    compare='diff',
                    method='newcomb',
                    alpha=0.05
                )

                status = 'No variation in injury outcome.'

                if lighting_test_table.sum(axis=0).gt(0).all():
                    chi2_result = chi2_contingency(
                        lighting_test_table,
                        correction=False)

                    min_expected = chi2_result.expected_freq.min()

                    if min_expected < 5:
                        fisher_result = fisher_exact(
                            lighting_test_table.to_numpy(dtype=int),
                            alternative='two-sided'
                        )

                        p_value = fisher_result.pvalue
                        test_method = 'Fisher exact test'
                    else:
                        chi2_stat = chi2_result.statistic
                        p_value = chi2_result.pvalue
                        dof = chi2_result.dof
                        test_method = 'Pearson chi-squared test'

                    status = 'Calculated'

            yearly_results.append({
                'Year': year,
                'nm_type': nm_type,
                'setting_field': setting_field,
                'setting': setting,
                'n_lighted': n_lighted,
                'n_unlighted': n_unlighted,
                'severe_lighted': severe_lighted,
                'severe_unlighted': severe_unlighted,
                'lighted_pct': p_lighted * 100,
                'unlighted_pct': p_unlighted * 100,
                'difference_percent': difference * 100,
                'chi2_stat': chi2_stat,
                'min_expected': min_expected,
                'test_method': test_method,
                'p_value': p_value,
                'lower_ci_percent': lower_ci * 100,
                'upper_ci_percent': upper_ci * 100,
                'dof': dof,
                'status': status
            })

    return pd.DataFrame(yearly_results)


def overall_comparison(df, nm_type):
    '''
    Compare severe-injury percentages for lighted and unlighted roadsways
    across all years in the supplied dataset for the
      specified non-motorist type.

    :param df: Crash dataframe, which may be filtered by county, locality,
     or other fields before calling this function
    :param nm_type: Exact primary non-motorist type to analyze, such as
     'Pedestrian' or 'Bicyclist' 
    :return: One-row dataframe containing counts, severe-injury percentages,
     the difference in percentage points, a Newcombe 95% confidence interval,
     and hypothesis-test results

    Severe injury includes fatal and suspected serious injuries recorded in
    NM_Inj for primary non-motorist. Other known outcomes include minor injury,
    possible injury, and no injury. Only dark/lighted and dark/unlighted 
    roadway records with known injury outcomes are included.

    Fisher's exact test is used when any expected count is below 5. Otherwise,
    Pearson's chi-square test is used without continuity correction. Testing 
    is skipped when any row or column total is zero. Unavailable numeric 
    results are recorded as NaN.
    '''

    severe_values = [
        'K: Killed',
        'A: Suspected Serious Injury'
    ]

    other_values = [
        'B: Suspected Minor Injury',
        'C: Possible Injury',
        'O: No Injury'
    ]

    lighting_conditions = [
        'Dark - Lighted Roadway',
        'Dark - Roadway Not Lighted',
    ]

    injuries = create_table(
        df,
        nm_type,
        ['LightCond', 'NM_Inj'])
    injuries = injuries.reindex(
            index=lighting_conditions,
            columns=severe_values + other_values,
            fill_value=0
        )


    overall_table = pd.DataFrame({
        'Severe injuries': injuries[severe_values].sum(axis=1),
        'Other outcomes': injuries[other_values].sum(axis=1),
    })

    totals = overall_table.sum(axis=1)
    proportions = overall_table['Severe injuries'] / totals

    lighted, unlighted = lighting_conditions

    # Get the severe injury counts and total counts for each light group
    severe_lighted = int(overall_table.loc[lighted, 'Severe injuries'])
    severe_unlighted = int(overall_table.loc[unlighted, 'Severe injuries'])
    n_lighted = int(totals.loc[lighted])
    n_unlighted = int(totals.loc[unlighted])

    difference = proportions.loc[unlighted] - proportions.loc[lighted]

    #Default results when a comparison or test cannot be calculated
    lower = np.nan
    upper = np.nan
    chi2_stat = np.nan
    p_value = np.nan
    min_expected = np.nan
    dof = np.nan
    test_method = 'Not calculated'
    status = 'Missing lighting group'
    
    if n_lighted >0 and n_unlighted > 0:
        lower, upper = confint_proportions_2indep(
            severe_unlighted,
            n_unlighted,
            severe_lighted,
            n_lighted,
            method = 'newcomb',
            compare = 'diff',
            alpha=0.05
        )

        status = 'No variation in injury outcome'

        if overall_table.sum(axis=0).gt(0).all():
            pearson = chi2_contingency(overall_table, correction=False)
            min_expected = pearson.expected_freq.min()

            if min_expected < 5:
                result = fisher_exact(
                    overall_table.to_numpy(),
                    alternative='two-sided'
                )
                test_method = 'Fisher exact test'
                p_value = result.pvalue
            else:
                test_method = 'Pearson chi-squared test'
                chi2_stat = pearson.statistic
                dof = pearson.dof
                p_value = pearson.pvalue

            status = 'Calculated'

    return pd.DataFrame([{
        'nm_type': nm_type,
        'n_lighted': n_lighted,
        'n_unlighted': n_unlighted,
        'severe_lighted': severe_lighted,
        'severe_unlighted': severe_unlighted,
        'lighted_pct': proportions.loc[lighted] * 100,
        'unlighted_pct': proportions.loc[unlighted] * 100,
        'difference_percent': difference * 100,
        'lower_ci_percent': lower * 100,
        'upper_ci_percent': upper * 100,
        'chi2_stat': chi2_stat,
        'min_expected': min_expected,
        'test_method': test_method,
        'p_value': p_value,
        'dof': dof,
        'status': status
    }])