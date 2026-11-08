-- =====================================================================
-- Practice 8 — STORED PROCEDURES
-- A procedure DOES something (insert / update / delete). Call it with CALL.
-- To hand a result back, a procedure uses an INOUT parameter.
-- Run functions.sql first: these procedures use is_valid_phone().
-- =====================================================================


-- ---------------------------------------------------------------------
-- Task 2: insert a new user; if the user already exists, update the phone
--   CALL upsert_contact('Aruzhan', '+77019998877');
-- "User" = first_name, the same "username" as in Practice 7.
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE upsert_contact(p_name TEXT, p_phone TEXT)
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT is_valid_phone(p_phone) THEN
        RAISE EXCEPTION 'Invalid phone: %', p_phone;
    END IF;

    IF EXISTS (SELECT 1 FROM phonebook WHERE first_name = p_name) THEN
        UPDATE phonebook SET phone = p_phone WHERE first_name = p_name;
    ELSE
        INSERT INTO phonebook (first_name, phone) VALUES (p_name, p_phone);
    END IF;
END;
$$;


-- ---------------------------------------------------------------------
-- Task 3: insert many users from two lists (names and phones).
-- A loop goes through the lists; an IF checks every phone.
-- Bad rows are NOT inserted. They are collected in p_invalid and returned.
--   CALL bulk_insert_contacts(ARRAY['Ali','Bad'], ARRAY['+77001112233','12ab'], NULL);
--   → p_invalid = {"Bad: 12ab (invalid phone)"}
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE bulk_insert_contacts(
    p_names         TEXT[],
    p_phones        TEXT[],
    INOUT p_invalid TEXT[] DEFAULT NULL
)
LANGUAGE plpgsql AS $$
DECLARE
    i INT;
BEGIN
    p_invalid := ARRAY[]::TEXT[];   -- start with an empty list

    IF COALESCE(array_length(p_names, 1), 0) <> COALESCE(array_length(p_phones, 1), 0) THEN
        RAISE EXCEPTION 'The names list and the phones list must have the same length';
    END IF;

    -- PostgreSQL arrays start at 1, not 0
    FOR i IN 1 .. COALESCE(array_length(p_names, 1), 0) LOOP

        IF COALESCE(trim(p_names[i]), '') = '' THEN
            p_invalid := p_invalid || ('(empty name): ' || COALESCE(p_phones[i], ''));

        ELSIF NOT is_valid_phone(p_phones[i]) THEN
            p_invalid := p_invalid || (p_names[i] || ': ' || COALESCE(p_phones[i], '') || ' (invalid phone)');

        ELSE
            -- Exception handling: if this one row fails (for example, the
            -- phone already belongs to someone else), record it and keep going
            -- instead of cancelling the whole list.
            BEGIN
                CALL upsert_contact(p_names[i], p_phones[i]);
            EXCEPTION
                WHEN unique_violation THEN
                    p_invalid := p_invalid || (p_names[i] || ': ' || p_phones[i] || ' (phone already used)');
            END;
        END IF;

    END LOOP;
END;
$$;


-- ---------------------------------------------------------------------
-- Task 5: delete contacts by username (first_name) OR by phone
--   CALL delete_contact('Timur', NULL);          -- returns how many were deleted
--   CALL delete_contact('+77074445566', NULL);
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE delete_contact(
    p_value         TEXT,
    INOUT p_deleted INT DEFAULT NULL
)
LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM phonebook
    WHERE first_name = p_value OR phone = p_value;

    GET DIAGNOSTICS p_deleted = ROW_COUNT;   -- how many rows the DELETE removed
END;
$$;
