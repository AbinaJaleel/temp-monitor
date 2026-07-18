-- Run this in the Supabase SQL editor to create the readings table.

create table if not exists temperature_readings (
    id                  bigint generated always as identity primary key,
    temperature         numeric(5, 2) not null,
    reading_date        date not null,
    reading_time        time not null,
    reading_timestamp   timestamptz not null default now()
);

-- Helpful index for date-range filtering used by the web app.
create index if not exists idx_temperature_readings_date
    on temperature_readings (reading_date);

-- Optional: enable Row Level Security and allow the anon key to
-- read/insert if you're using the public "anon" key instead of the
-- service_role key. Skip this if you're using the service_role key.
alter table temperature_readings enable row level security;

create policy "Allow anon read" on temperature_readings
    for select using (true);

create policy "Allow anon insert" on temperature_readings
    for insert with check (true);
