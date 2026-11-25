SELECT
"LightCond",
COUNT(*) AS total_records,
COUNT(*) FILTER (
    WHERE "NM_Inj" IN (
        'K: Killed',
        'A: Suspected Serious Injury'
    )
) AS severe_injuries,
ROUND(
    100.0 * COUNT(*) FILTER (
        WHERE "NM_Inj" IN (
            'K: Killed',
            'A: Suspected Serious Injury'
        )
    ) / COUNT(*), 2
) AS severe_injury_percentage
FROM cleaned_crashes
WHERE "NM_Type" = 'Pedestrian'
GROUP BY "LightCond"
ORDER BY "LightCond";

SELECT
    "Locality",
    "LightCond",
    COUNT(*) AS total_records,
    COUNT(*) FILTER (
        WHERE "NM_Inj" IN (
            'K: Killed',
            'A: Suspected Serious Injury'
        )
    ) AS severe_injuries,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE "NM_Inj" IN (
                'K: Killed',
                'A: Suspected Serious Injury'
            )
        ) / COUNT(*), 2
    ) AS severe_injury_percentage
    FROM cleaned_crashes
    WHERE "NM_Type" = 'Pedestrian'
    GROUP BY "Locality", "LightCond"
    ORDER BY "Locality", "LightCond";

SELECT
	"CrashYear",
    "Locality",
    "LightCond",
    COUNT(*) AS total_records,
    COUNT(*) FILTER (
        WHERE "NM_Inj" IN (
            'K: Killed',
            'A: Suspected Serious Injury'
        )
    ) AS severe_injuries,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE "NM_Inj" IN (
                'K: Killed',
                'A: Suspected Serious Injury'
            )
        ) / COUNT(*), 2
    ) AS severe_injury_percentage
    FROM cleaned_crashes
    WHERE "NM_Type" = 'Pedestrian'
    GROUP BY "CrashYear", "Locality", "LightCond"
    ORDER BY "CrashYear", "Locality", "LightCond";