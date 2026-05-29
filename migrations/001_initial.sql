-- WhatsApp Sales Assistant — initial schema

create extension if not exists "uuid-ossp";

-- Leads: one row per WhatsApp contact
create table if not exists leads (
    id uuid primary key default uuid_generate_v4(),
    phone varchar(30) unique not null,
    name varchar(255),
    stage varchar(50) not null default 'GREETING',
    -- GREETING | QUALIFICATION | PRESENTATION | NEGOTIATION | CLOSED | LOST
    qualified boolean default false,
    interest text,           -- main interest captured during qualification
    budget varchar(100),     -- budget range mentioned by lead
    notes text,              -- internal notes
    last_activity_at timestamptz default now(),
    created_at timestamptz default now()
);

-- Conversations: one per lead (1-to-1 mapping for now)
create table if not exists conversations (
    id uuid primary key default uuid_generate_v4(),
    lead_id uuid not null references leads(id) on delete cascade,
    created_at timestamptz default now()
);

-- Messages: full conversation history
create table if not exists messages (
    id uuid primary key default uuid_generate_v4(),
    conversation_id uuid not null references conversations(id) on delete cascade,
    role varchar(20) not null check (role in ('user', 'assistant')),
    content text not null,
    created_at timestamptz default now()
);

-- Processed message IDs for deduplication (WhatsApp can retry webhooks)
create table if not exists processed_messages (
    whatsapp_message_id varchar(100) primary key,
    processed_at timestamptz default now()
);

-- Products / services catalogue (used to populate the assistant's context)
create table if not exists products (
    id uuid primary key default uuid_generate_v4(),
    name varchar(255) not null,
    description text,
    price_from numeric(12,2),
    price_to numeric(12,2),
    active boolean default true,
    created_at timestamptz default now()
);

-- Scheduled reminders
create table if not exists reminders (
    id uuid primary key default uuid_generate_v4(),
    lead_id uuid not null references leads(id) on delete cascade,
    scheduled_at timestamptz not null,
    message text not null,
    sent boolean default false,
    sent_at timestamptz,
    created_at timestamptz default now()
);

-- Indexes
create index if not exists idx_leads_phone on leads(phone);
create index if not exists idx_leads_stage on leads(stage);
create index if not exists idx_leads_last_activity on leads(last_activity_at);
create index if not exists idx_messages_conversation on messages(conversation_id, created_at);
create index if not exists idx_reminders_scheduled on reminders(scheduled_at) where not sent;
