-- =====================================================================
-- TSIS 1 — schema (safe to run many times)
-- Works on a fresh database AND on a database that still has the
-- Practice 7/8 table "phonebook": that table is renamed to "contacts"
-- and its old phone column is moved into the new "phones" table.
-- =====================================================================

-- ---------- groups -----------------------------------------------------
CREATE TABLE IF NOT EXISTS groups (
    id   SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL
);

INSERT INTO groups (name)
VALUES ('Family'), ('Work'), ('Friend'), ('Other')
ON CONFLICT (name) DO NOTHING;

-- ---------- contacts ---------------------------------------------------
-- Practice 8 called the table "phonebook"; the task calls it "contacts".
DO $$
BEGIN
    IF to_regclass('public.contacts') IS NULL
       AND to_regclass('public.phonebook') IS NOT NULL THEN
        ALTER TABLE phonebook RENAME TO contacts;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS contacts (
    id         SERIAL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name  VARCHAR(50)
);

ALTER TABLE contacts
    ADD COLUMN IF NOT EXISTS email      VARCHAR(100),
    ADD COLUMN IF NOT EXISTS birthday   DATE,
    ADD COLUMN IF NOT EXISTS group_id   INTEGER REFERENCES groups(id),
    ADD COLUMN IF NOT EXISTS created_at TIMESTAMP NOT NULL DEFAULT now();  -- "date added"

-- ---------- phones (1 contact -> many phones) --------------------------
CREATE TABLE IF NOT EXISTS phones (
    id         SERIAL PRIMARY KEY,
    contact_id INTEGER REFERENCES contacts(id) ON DELETE CASCADE,
    phone      VARCHAR(20) NOT NULL,
    type       VARCHAR(10) CHECK (type IN ('home', 'work', 'mobile')),
    UNIQUE (contact_id, phone)          -- the same number twice on one contact makes no sense
);

CREATE INDEX IF NOT EXISTS phones_contact_id_idx ON phones (contact_id);

-- ---------- move old single phone column into phones -------------------
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_schema = 'public'
                 AND table_name   = 'contacts'
                 AND column_name  = 'phone') THEN
        INSERT INTO phones (contact_id, phone, type)
        SELECT id, phone, 'mobile' FROM contacts WHERE phone IS NOT NULL
        ON CONFLICT (contact_id, phone) DO NOTHING;

        ALTER TABLE contacts DROP COLUMN phone;
    END IF;
END $$;
