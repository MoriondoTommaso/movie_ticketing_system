-- =====================================================================
--  The last seat: lost update and SELECT ... FOR UPDATE (two sessions)
--  In the style of tx_lecture1_steps.sql, STEP 5 ("the last copy").
--
--  Start from a freshly loaded cinema_dev database (schema.sql + data.sql).
--  Screening 101 is in theater 1: capacity 10, sold_tickets 9
--  (purchases 301 = 5 tickets + 302 = 4 tickets), so exactly ONE seat is left.
--
--  Open two mysql connections (two terminal windows). Run ONE statement at
--  a time, in the order shown. Lines marked SESSION A go in the first window;
--  lines marked SESSION B go in the second.
--  Session B blocks for at most innodb_lock_wait_timeout (50 s by default):
--  complete Session A's steps within that time, or B gets ERROR 1205.
--
--  Raw SQL skips the application's checks (for example "screening must be in
--  the future"). Only the screening-row lock is demonstrated here.
-- =====================================================================
USE cinema_dev;

-- ---------------------------------------------------------------------
--  PART 1 · WITH the lock: SELECT ... FOR UPDATE OF s
-- ---------------------------------------------------------------------
-- SESSION A
START TRANSACTION;
-- SESSION A
SELECT t.capacity, s.sold_tickets
FROM screenings s
JOIN theaters t ON t.theater_id = s.theater_id
WHERE s.screening_id = 101
FOR UPDATE OF s;
--   → capacity 10, sold_tickets 9   (A now holds the lock on screening row 101)
-- SESSION B
START TRANSACTION;
-- SESSION B
SELECT t.capacity, s.sold_tickets
FROM screenings s
JOIN theaters t ON t.theater_id = s.theater_id
WHERE s.screening_id = 101
FOR UPDATE OF s;
--   → (no result yet: B waits for session A's lock)
-- SESSION A
INSERT INTO purchases
    (client_id, screening_id, payment_method_id, quantity,
     unit_price, total_amount, purchased_at)
VALUES (11, 101, 201, 1, 15.00, 15.00, NOW());
--   → Query OK, 1 row affected
-- SESSION A
UPDATE screenings SET sold_tickets = sold_tickets + 1
WHERE screening_id = 101;
--   → Query OK, 1 row affected   (sold_tickets 9 → 10)
-- SESSION A
COMMIT;
--   → A releases the lock
-- SESSION B   (its waiting SELECT now returns)
--   → capacity 10, sold_tickets 10   (waited for session A's lock; 10 >= 10, so no seat is left)
-- SESSION B
ROLLBACK;
--   → B books nothing; sold_tickets stays 10 for 10 seats

-- ---------------------------------------------------------------------
--  PART 2 · WITHOUT the lock: plain SELECT (lost check, overbooking)
-- ---------------------------------------------------------------------
-- WITHOUT  (shown for comparison: reload schema.sql + data.sql first, then
--           run only this part, uncommenting it one statement at a time)
-- SESSION A
-- START TRANSACTION;
-- SESSION A
-- SELECT t.capacity, s.sold_tickets
-- FROM screenings s
-- JOIN theaters t ON t.theater_id = s.theater_id
-- WHERE s.screening_id = 101;
--   → capacity 10, sold_tickets 9   (one seat left, A decides to book)
-- SESSION B
-- START TRANSACTION;
-- SESSION B
-- SELECT t.capacity, s.sold_tickets
-- FROM screenings s
-- JOIN theaters t ON t.theater_id = s.theater_id
-- WHERE s.screening_id = 101;
--   → capacity 10, sold_tickets 9   (no wait: B also sees one seat left and decides to book)
-- SESSION A
-- INSERT INTO purchases
--     (client_id, screening_id, payment_method_id, quantity,
--      unit_price, total_amount, purchased_at)
-- VALUES (11, 101, 201, 1, 15.00, 15.00, NOW());
-- SESSION A
-- UPDATE screenings SET sold_tickets = sold_tickets + 1
-- WHERE screening_id = 101;
--   → sold_tickets 9 → 10
-- SESSION A
-- COMMIT;
-- SESSION B
-- INSERT INTO purchases
--     (client_id, screening_id, payment_method_id, quantity,
--      unit_price, total_amount, purchased_at)
-- VALUES (11, 101, 201, 1, 15.00, 15.00, NOW());
-- SESSION B
-- UPDATE screenings SET sold_tickets = sold_tickets + 1
-- WHERE screening_id = 101;
--   → sold_tickets 10 → 11   (UPDATE uses the latest committed value, but B's
--     capacity check was based on the stale 9 it read earlier)
-- SESSION B
-- COMMIT;
-- SESSION A or B
-- SELECT sold_tickets FROM screenings WHERE screening_id = 101;
--   → 11   (11 tickets sold for 10 seats: overbooked)

-- ---------------------------------------------------------------------
--  CHECK · sold_tickets must equal the sum of purchase quantities
-- ---------------------------------------------------------------------
-- SESSION A
SELECT s.screening_id,
       s.sold_tickets,
       COALESCE(SUM(p.quantity), 0) AS purchased_quantity
FROM screenings s
LEFT JOIN purchases p ON p.screening_id = s.screening_id
GROUP BY s.screening_id, s.sold_tickets
HAVING s.sold_tickets <> COALESCE(SUM(p.quantity), 0);
--   → Empty set   (after Part 1: screening 101 has 10 sold = 5 + 4 + 1)
--   Note: after Part 2 this also returns no rows (11 sold = 5 + 4 + 1 + 1),
--   because both sessions updated the counter AND inserted a purchase. The
--   overbooking only shows when you compare with the theater capacity:
-- SESSION A
SELECT s.screening_id, t.capacity, s.sold_tickets
FROM screenings s
JOIN theaters t ON t.theater_id = s.theater_id
WHERE s.sold_tickets > t.capacity;
--   → Empty set after Part 1;   after Part 2 → 101 | 10 | 11
