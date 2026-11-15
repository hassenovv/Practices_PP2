-- =====================================================================
-- TSIS 1 — functions & procedures
--
-- Part A  NEW in TSIS 1:  find_contact_id, add_phone, move_to_group,
--                         search_contacts (rewritten for the new schema)
-- Part B  Practice 8 objects that MUST be adapted, because the old
--         phonebook.phone column no longer exists (phones are now in the
--         phones table). Their behaviour is the same as before;
--         is_valid_phone and bulk_insert_contacts are unchanged and only
--         repeated here so this folder runs on its own.
-- =====================================================================


-- ---------------------------------------------------------------------
-- Part B (first, because Part A uses is_valid_phone)
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION is_valid_phone(p_phone TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN p_phone IS NOT NULL AND p_phone ~ '^\+?[0-9]{10,15}$';
END;
$$ LANGUAGE plpgsql;


-- ---------------------------------------------------------------------
-- Part A.1  helper: contact name -> id
--   Matches "First Last" (or just "First", like Practice 8 did).
--   Returns NULL when nobody matches; raises when the name is ambiguous.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION find_contact_id(p_name TEXT)
RETURNS INT AS $$
DECLARE
    v_ids INT[];
BEGIN
    SELECT array_agg(c.id ORDER BY c.id) INTO v_ids
    FROM contacts AS c
    WHERE lower(trim(c.first_name || ' ' || COALESCE(c.last_name, ''))) = lower(trim(p_name));

    IF v_ids IS NULL THEN                      -- fall back to first name only
        SELECT array_agg(c.id ORDER BY c.id) INTO v_ids
        FROM contacts AS c
        WHERE lower(c.first_name) = lower(trim(p_name));
    END IF;

    IF v_ids IS NULL THEN
        RETURN NULL;
    ELSIF array_length(v_ids, 1) > 1 THEN
        RAISE EXCEPTION 'More than one contact is called "%": use the full name', p_name;
    END IF;
    RETURN v_ids[1];
END;
$$ LANGUAGE plpgsql;


-- ---------------------------------------------------------------------
-- Part A.2  add_phone: add one more phone number to an existing contact
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE add_phone(
    p_contact_name VARCHAR,
    p_phone        VARCHAR,
    p_type         VARCHAR
)
LANGUAGE plpgsql AS $$
DECLARE
    v_id INT;
BEGIN
    IF p_type IS NULL OR p_type NOT IN ('home', 'work', 'mobile') THEN
        RAISE EXCEPTION 'Phone type must be home, work or mobile (got %)', p_type;
    END IF;
    IF NOT is_valid_phone(p_phone) THEN
        RAISE EXCEPTION 'Invalid phone: %', p_phone;
    END IF;

    v_id := find_contact_id(p_contact_name);
    IF v_id IS NULL THEN
        RAISE EXCEPTION 'Contact not found: %', p_contact_name;
    END IF;

    BEGIN
        INSERT INTO phones (contact_id, phone, type) VALUES (v_id, p_phone, p_type);
    EXCEPTION
        WHEN unique_violation THEN
            RAISE EXCEPTION '% already has the phone %', p_contact_name, p_phone;
    END;
END;
$$;


-- ---------------------------------------------------------------------
-- Part A.3  move_to_group: change a contact's group (creates the group)
-- ---------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE move_to_group(
    p_contact_name VARCHAR,
    p_group_name   VARCHAR
)
LANGUAGE plpgsql AS $$
DECLARE
    v_contact INT;
    v_group   INT;
BEGIN
    IF COALESCE(trim(p_group_name), '') = '' THEN
        RAISE EXCEPTION 'Group name must not be empty';
    END IF;

    v_contact := find_contact_id(p_contact_name);
    IF v_contact IS NULL THEN
        RAISE EXCEPTION 'Contact not found: %', p_contact_name;
    END IF;

    -- "family" and "Family" are the same group
    SELECT g.id INTO v_group FROM groups AS g WHERE lower(g.name) = lower(trim(p_group_name));
    IF v_group IS NULL THEN
        INSERT INTO groups (name) VALUES (trim(p_group_name)) RETURNING id INTO v_group;
    END IF;

    UPDATE contacts SET group_id = v_group WHERE id = v_contact;
END;
$$;


-- ---------------------------------------------------------------------
-- Part A.4  search_contacts: name, e-mail and ALL phones
--   Replaces the Practice 8 version (same name, same one TEXT argument,
--   but it now also returns e-mail, birthday, group and every phone).
-- ---------------------------------------------------------------------
DROP FUNCTION IF EXISTS search_contacts(TEXT);

CREATE FUNCTION search_contacts(p_query TEXT)
RETURNS TABLE(id INT, first_name VARCHAR, last_name VARCHAR, email VARCHAR,
              birthday DATE, group_name VARCHAR, phones TEXT) AS $$
BEGIN
    RETURN QUERY
        SELECT c.id, c.first_name, c.last_name, c.email, c.birthday, g.name,
               (SELECT string_agg(ph.phone || ' (' || ph.type || ')', ', ' ORDER BY ph.id)
                FROM phones AS ph WHERE ph.contact_id = c.id)
        FROM contacts AS c
        LEFT JOIN groups AS g ON g.id = c.group_id
        WHERE c.first_name ILIKE '%' || p_query || '%'
           OR c.last_name  ILIKE '%' || p_query || '%'
           OR c.email      ILIKE '%' || p_query || '%'
           OR EXISTS (SELECT 1 FROM phones AS ph
                      WHERE ph.contact_id = c.id
                        AND ph.phone LIKE '%' || p_query || '%')
        ORDER BY c.id;
END;
$$ LANGUAGE plpgsql;


-- ---------------------------------------------------------------------
-- Part B (continued) — Practice 8 objects adapted to the new schema
-- ---------------------------------------------------------------------

-- Pagination: still get_contacts_page(limit, offset); two optional extra
-- arguments let the console combine paging with sort and group filter.
DROP FUNCTION IF EXISTS get_contacts_page(INT, INT);
DROP FUNCTION IF EXISTS get_contacts_page(INT, INT, TEXT, TEXT);

CREATE FUNCTION get_contacts_page(
    p_limit  INT,
    p_offset INT,
    p_sort   TEXT DEFAULT 'name',      -- 'name' | 'birthday' | 'date'
    p_group  TEXT DEFAULT NULL        -- NULL = all groups
)
RETURNS TABLE(id INT, first_name VARCHAR, last_name VARCHAR, email VARCHAR,
              birthday DATE, group_name VARCHAR, phones TEXT) AS $$
BEGIN
    IF p_limit <= 0 OR p_offset < 0 THEN
        RAISE EXCEPTION 'Limit must be > 0 and offset must be >= 0 (got limit %, offset %)',
                        p_limit, p_offset;
    END IF;
    IF p_sort NOT IN ('name', 'birthday', 'date') THEN
        RAISE EXCEPTION 'Sort must be name, birthday or date (got %)', p_sort;
    END IF;

    RETURN QUERY
        SELECT c.id, c.first_name, c.last_name, c.email, c.birthday, g.name,
               (SELECT string_agg(ph.phone || ' (' || ph.type || ')', ', ' ORDER BY ph.id)
                FROM phones AS ph WHERE ph.contact_id = c.id)
        FROM contacts AS c
        LEFT JOIN groups AS g ON g.id = c.group_id
        WHERE p_group IS NULL OR lower(g.name) = lower(p_group)
        ORDER BY
            CASE WHEN p_sort = 'name'     THEN lower(c.first_name || ' ' || COALESCE(c.last_name, '')) END,
            CASE WHEN p_sort = 'birthday' THEN c.birthday   END NULLS LAST,   -- no birthday -> at the end
            CASE WHEN p_sort = 'date'     THEN c.created_at END,
            c.id                                                              -- stable pages
        LIMIT p_limit
        OFFSET p_offset;
END;
$$ LANGUAGE plpgsql;


-- Upsert: new name -> new contact with a mobile phone;
--         existing name -> that contact's first phone is replaced.
CREATE OR REPLACE PROCEDURE upsert_contact(p_name TEXT, p_phone TEXT)
LANGUAGE plpgsql AS $$
DECLARE
    v_id INT;
BEGIN
    IF NOT is_valid_phone(p_phone) THEN
        RAISE EXCEPTION 'Invalid phone: %', p_phone;
    END IF;

    v_id := find_contact_id(p_name);

    IF v_id IS NULL THEN
        INSERT INTO contacts (first_name) VALUES (p_name) RETURNING id INTO v_id;
        INSERT INTO phones (contact_id, phone, type) VALUES (v_id, p_phone, 'mobile');
    ELSE
        UPDATE phones SET phone = p_phone
        WHERE id = (SELECT min(ph.id) FROM phones AS ph WHERE ph.contact_id = v_id);
        IF NOT FOUND THEN
            INSERT INTO phones (contact_id, phone, type) VALUES (v_id, p_phone, 'mobile');
        END IF;
    END IF;
END;
$$;


-- Bulk insert: unchanged from Practice 8.
CREATE OR REPLACE PROCEDURE bulk_insert_contacts(
    p_names         TEXT[],
    p_phones        TEXT[],
    INOUT p_invalid TEXT[] DEFAULT NULL
)
LANGUAGE plpgsql AS $$
DECLARE
    i INT;
BEGIN
    p_invalid := ARRAY[]::TEXT[];

    IF COALESCE(array_length(p_names, 1), 0) <> COALESCE(array_length(p_phones, 1), 0) THEN
        RAISE EXCEPTION 'The names list and the phones list must have the same length';
    END IF;

    FOR i IN 1 .. COALESCE(array_length(p_names, 1), 0) LOOP
        IF COALESCE(trim(p_names[i]), '') = '' THEN
            p_invalid := p_invalid || ('(empty name): ' || COALESCE(p_phones[i], ''));
        ELSIF NOT is_valid_phone(p_phones[i]) THEN
            p_invalid := p_invalid || (p_names[i] || ': ' || COALESCE(p_phones[i], '') || ' (invalid phone)');
        ELSE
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


-- Delete by first name or by ANY of the contact's phones
-- (the contact's phones go with it: ON DELETE CASCADE).
CREATE OR REPLACE PROCEDURE delete_contact(
    p_value         TEXT,
    INOUT p_deleted INT DEFAULT NULL
)
LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM contacts
    WHERE first_name = p_value
       OR id IN (SELECT ph.contact_id FROM phones AS ph WHERE ph.phone = p_value);

    GET DIAGNOSTICS p_deleted = ROW_COUNT;
END;
$$;
