-- Optional live-demo date shift for the DEVELOPMENT schema only.
-- Run ONCE, immediately after data.sql, before any CLI activity. It moves the
-- seed (anchor D = 2026-11-23) forward by DATEDIFF(CURDATE(), D) days so its
-- screenings are in the future. Prices are unchanged: releases and screenings
-- move together, so every release-to-screening gap stays the same.
-- NEVER run on the TEST_DB_* schema: tests and the last-seat demo expect the
-- fixed 2026-11-23 dates. A second run shifts again; reload instead.
SET @demo_shift_days = DATEDIFF(CURDATE(), '2026-11-23');

START TRANSACTION;
UPDATE movies
SET release_date = DATE_ADD(release_date, INTERVAL @demo_shift_days DAY);
UPDATE screenings
SET starts_at = DATE_ADD(starts_at, INTERVAL @demo_shift_days DAY);
UPDATE purchases
SET purchased_at = DATE_ADD(purchased_at, INTERVAL @demo_shift_days DAY);
COMMIT;
