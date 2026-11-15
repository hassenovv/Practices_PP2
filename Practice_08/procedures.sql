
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
