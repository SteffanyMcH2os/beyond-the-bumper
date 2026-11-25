from IPython.display import display
import pandas as pd

def find_min_max(analysis):
    '''
    Print the minimum and maximum percentage point differences for each
    setting.

    :param analysis: Summary dataframe containing setting and 
    difference_percent columns.
    :return: None. Results are printed to the console.

    Missing differences are excluded from the minimum and maximum calculations.
    '''

    for subsetting in analysis['setting'].unique():
        print(subsetting + ':')
        print(f'Min percentage difference: {analysis[analysis['setting'] == subsetting].difference_percent.min()}')
        print(f'Max percentage difference: {analysis[analysis['setting'] == subsetting].difference_percent.max()}')


def find_p_values(analysis):
    '''
    Print the minimum and maximum p-values for each setting.

    :param analysis: Summary dataframe containing setting and p_value columns.
    :return: None. Results are printed to the console.

    Missing p-values are excluded. These ranges summarize the tests but do not
    account for multiple comparisons. 
    '''
    for subsetting in analysis['setting'].unique():
        print(subsetting + ':')
        print(f'Min p_value: {analysis[analysis['setting'] == subsetting].p_value.min()}')
        print(f'Max p_value: {analysis[analysis['setting'] == subsetting].p_value.max()}')


def ci_visual(analysis):
    '''
    Display one yearly difference plot for each setting. Each point shows the
    difference in severe-injury percentage between unlighted and lighted 
    roadway crashes, with error bars showing the 95% confidence interval.

    :param analysis: Summary dataframe containing setting, Year,
    difference_percent, lower_ci_percent, and upper_ci_percent columns.
    :return: None. Plots are displayed in the console.

    All differences and confidence intervals are in percentage points.

    The horizontal reference line marks zero difference.
    '''

    import matplotlib.pyplot as plt

    for setting, setting_data in analysis.groupby('setting', sort=False):
        setting_data = setting_data.sort_values('Year')

        years = setting_data['Year']
        differences = setting_data['difference_percent']
        lower_ci_percent = differences - setting_data['lower_ci_percent']
        upper_ci_percent = setting_data['upper_ci_percent'] - differences

        fig, ax = plt.subplots(figsize=(10, 6))

        ax.errorbar(
            years,
            differences,
            yerr=[
                lower_ci_percent,
                upper_ci_percent
            ],
            marker='o',
            capsize=5,
        )

        ax.axhline(0, color='black', linestyle='--')
        ax.set_xticks(years.unique())
        ax.tick_params(axis='x', rotation=45)

        ax.set_xlabel('Crash Year')
        ax.set_ylabel(
            'Difference in severe-injury percentage\n'
            '(unlighted minus lighted, percentage points)'
        )
        ax.set_title(
            f'Nighttime non-motorist injury severity by year and {setting}\n'
            'Points show differences, bars show 95% confidence intervals'
        )

        plt.tight_layout()
        plt.show()


def crosstab_function(df, setting_field):
    '''
    Display a crosstab of severe-injury counts and percentages by lighting
    condition for the specified setting field.

    :param df: Dataframe containing the setting field, LightCond, and 
    injury_group columns. injury_group must use 'severe_injury' and
    'other_known_outcome' as values.
    :param setting_field: Column defining the settings to compare, such as 
    'Locality', 'UrbanRural', or 'County'.
    :return: None. Crosstabs are displayed in the console.

    Severe-injury percentages are calculated for each combination of setting and
    lighting condition.

    Differences are calculated as the unlighted severe-injury percentage minus 
    the lighted severe-injury percentage, in percentage points. A positive 
    difference indicates a higher severe-injury percentage for unlighted 
    roadway crashes. Missing lighting groups produce missing differences.

    Filter the dataset to the desired non-motorist type before calling this
    function. This exploratory summary does not calulate confidence intervals
    or hypothesis tests.
    '''

    counts = pd.crosstab(
        [
            df[setting_field],
            df['LightCond']
        ],
        df['injury_group']
    ).reindex(
        columns=['severe_injury', 'other_known_outcome'],
        fill_value=0
    )

    severe_pct = (
        counts['severe_injury'] / counts.sum(axis=1)
    ) * 100.0

    comparison = severe_pct.unstack('LightCond').reindex(
        columns=[
            'Dark - Lighted Roadway',
            'Dark - Roadway Not Lighted'
        ]
    )
    comparison.columns = [
        'Lighted severe injury %',
        'Unlighted severe injury %'
    ]
    comparison['Difference (% points)'] = (
            comparison['Unlighted severe injury %'] - comparison['Lighted severe injury %']
    )

    # Number of records per comparison
    display(counts)
    # Severe-injury percentages and percentage point differences by setting
    display(comparison.round(2))