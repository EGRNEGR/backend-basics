-- Проверяем ограничение без HTTP и без предварительного SELECT свободного времени.
BEGIN;
DO $$
DECLARE
    room bigint;
    owner_id bigint;
    first_id bigint;
    start_time timestamptz := date_trunc('day', now()) + interval '10 days 10 hours';
BEGIN
    SELECT id INTO STRICT owner_id FROM users WHERE username = 'alice';
    INSERT INTO resources(name, capacity) VALUES ('GiST test', 4) RETURNING id INTO room;
    INSERT INTO bookings(resource_id, user_id, starts_at, ends_at, calendar_data_stale, idem_key)
    VALUES (room, owner_id, start_time, start_time + interval '1 hour', false, gen_random_uuid())
    RETURNING id INTO first_id;

    BEGIN
        INSERT INTO bookings(resource_id, user_id, starts_at, ends_at, calendar_data_stale, idem_key)
        VALUES (room, owner_id, start_time + interval '30 minutes',
                start_time + interval '2 hours', false, gen_random_uuid());
        RAISE EXCEPTION 'Database accepted an overlap';
    EXCEPTION WHEN exclusion_violation THEN
        RAISE NOTICE 'Overlap blocked: %', SQLSTATE;
    END;

    UPDATE bookings SET status = 'cancelled' WHERE id = first_id;
    INSERT INTO bookings(resource_id, user_id, starts_at, ends_at, calendar_data_stale, idem_key)
    VALUES (room, owner_id, start_time, start_time + interval '1 hour', false, gen_random_uuid());
    RAISE NOTICE 'Slot available after cancellation';
END $$;
ROLLBACK;
