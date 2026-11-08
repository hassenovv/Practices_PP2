-- =====================================================================
-- Practice 8 — FUNCTIONS
-- A function RETURNS something (a value or a table). Call it with SELECT.
-- Uses the phonebook table from Practice 7:
--   phonebook(id, first_name, last_name, phone UNIQUE)
-- =====================================================================


-- ---------------------------------------------------------------------
-- Helper: is this phone number valid?
-- Valid = optional "+" at the start, then 10 to 15 digits. Nothing else.
--   is_valid_phone('+77011112233')  -> true
--   is_valid_phone('12ab')          -> false
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION is_valid_phone(p_phone TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    -- "~" means "matches this regular expression"
    RETURN p_phone IS NOT NULL AND p_phone ~ '^\+?[0-9]{10,15}$';
END;
$$ LANGUAGE plpgsql;


-- ---------------------------------------------------------------------
-- Task 1: return all contacts matching a pattern
-- (part of the first name, last name, or phone number)
--   SELECT * FROM search_contacts('ma');
--   SELECT * FROM search_contacts('7702');
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION search_contacts(p_pattern TEXT)
RETURNS TABLE(id INT, first_name VARCHAR, last_name VARCHAR, phone VARCHAR) AS $$
BEGIN
    -- "c." in front of every column is important: the output columns above
    -- have the same names, and without "c." PostgreSQL can't tell them apart.
    RETURN QUERY
        SELECT c.id, c.first_name, c.last_name, c.phone
        FROM phonebook AS c
        WHERE c.first_name ILIKE '%' || p_pattern || '%'
           OR c.last_name  ILIKE '%' || p_pattern || '%'
           OR c.phone      LIKE  '%' || p_pattern || '%'
        ORDER BY c.id;
END;
$$ LANGUAGE plpgsql;


-- ---------------------------------------------------------------------
-- Task 4: return one "page" of contacts (pagination)
--   SELECT * FROM get_contacts_page(3, 0);   -- page 1: rows 1-3
--   SELECT * FROM get_contacts_page(3, 3);   -- page 2: rows 4-6
-- LIMIT  = how many rows to take
-- OFFSET = how many rows to skip first
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION get_contacts_page(p_limit INT, p_offset INT)
RETURNS TABLE(id INT, first_name VARCHAR, last_name VARCHAR, phone VARCHAR) AS $$
BEGIN
    IF p_limit <= 0 OR p_offset < 0 THEN
        RAISE EXCEPTION 'Limit must be > 0 and offset must be >= 0 (got limit %, offset %)',
                        p_limit, p_offset;
    END IF;

    RETURN QUERY
        SELECT c.id, c.first_name, c.last_name, c.phone
        FROM phonebook AS c
        ORDER BY c.id          -- pages only make sense in a fixed order
        LIMIT p_limit
        OFFSET p_offset;
END;
$$ LANGUAGE plpgsql;
