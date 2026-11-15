
CREATE OR REPLACE FUNCTION is_valid_phone(p_phone TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    -- "~" means "matches this regular expression"
    RETURN p_phone IS NOT NULL AND p_phone ~ '^\+?[0-9]{10,15}$';
END;
$$ LANGUAGE plpgsql;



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
