-- Runs once, when the database starts with an empty data folder.
CREATE TABLE IF NOT EXISTS orders (
    order_id     UUID PRIMARY KEY,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
