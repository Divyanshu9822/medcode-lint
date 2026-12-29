-- Covers visits from 2018 on, so it needs the stage 3 codes from before and after October 2020.
SELECT patient_id
FROM visits
WHERE diagnosis IN ('N18.3', 'N18.30', 'N18.31', 'N18.32');
