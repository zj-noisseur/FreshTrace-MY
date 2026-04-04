-- Ensure UUID generation is available (standard in Postgres 13+)
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Seed Personas (Farmers and Middlemen)
INSERT INTO personas (id, name, role, district) VALUES
(gen_random_uuid(), 'Leelim Poultry Enterprise', 'farmer', 'Kerian'),
(gen_random_uuid(), 'Ng Kean Lee', 'farmer', 'Larut Dan Matang'),
(gen_random_uuid(), 'DLH Farm Sdn. Bhd', 'farmer', 'Manjung'),
(gen_random_uuid(), 'T&H Hightech Close House', 'farmer', 'Kerian'),
(gen_random_uuid(), 'Rahman Broiler Collection', 'middleman', 'Kinta'),
(gen_random_uuid(), 'Wong Ah Chai Poultry Trading', 'middleman', 'Kuala Kangsar'),
(gen_random_uuid(), 'Siva Ayam Hidup Enterprise', 'middleman', 'Batang Padang'),
(gen_random_uuid(), 'Perak Independent Broiler Link Enterprise', 'middleman', 'Larut Dan Matang'),
(gen_random_uuid(), 'Best Broiler Traders Enterprise', 'middleman', 'Manjung'),
(gen_random_uuid(), 'MK Broiler Aggregators Sdn Bhd', 'middleman', 'Batang Padang'),
(gen_random_uuid(), 'Zaini Poultry Collection Enterprise', 'middleman', 'Kinta'),
(gen_random_uuid(), 'Heng Lim Trading', 'middleman', 'Hilir Perak')
ON CONFLICT (name) DO NOTHING;

-- 2. Seed Contract Blocks
INSERT INTO contract_blocks (id, districts, target_volume, current_volume, desired_price, pickup_weeks, status, creator, terms, markers) VALUES
('block-a', '["Kerian", "Selama"]'::jsonb, 50000, 35000, 4.20, '["Week 42", "Week 43"]'::jsonb, 'funding', 'Leelim Poultry Enterprise', 'Delivery to Ipoh collection point weekly.', '[{"lng": 100.46, "lat": 5.01}, {"lng": 100.69, "lat": 5.22}]'::jsonb),
('block-b', '["Manjung"]'::jsonb, 100000, 100000, 4.30, '["Week 44"]'::jsonb, 'bidding', 'DLH Farm Sdn. Bhd', 'Delivery direct to processing plant.', '[{"lng": 100.66, "lat": 4.29}, {"lng": 100.69, "lat": 4.21}]'::jsonb),
('block-c', '["Hilir Perak"]'::jsonb, 40000, 40000, 4.40, '["Week 45"]'::jsonb, 'pending_signature', 'Ng Kean Lee', 'Standard Grade A Only, Farm-Gate Pickup', '[{"lng": 101.02, "lat": 4.00}, {"lng": 100.95, "lat": 3.98}]'::jsonb)
ON CONFLICT (id) DO NOTHING;

-- 3. Seed Pledges (Linked to Blocks)
INSERT INTO contract_pledges (id, block_id, farmer_name, amount, pref_date) VALUES
(gen_random_uuid(), 'block-a', 'Leelim Poultry Enterprise', 15000, 'Week 42'),
(gen_random_uuid(), 'block-a', 'T&H Hightech Close House', 20000, 'Week 43'),
(gen_random_uuid(), 'block-b', 'DLH Farm Sdn. Bhd', 60000, 'Week 44'),
(gen_random_uuid(), 'block-b', 'Ng Kean Lee', 40000, 'Week 44'),
(gen_random_uuid(), 'block-c', 'Ng Kean Lee', 20000, 'Week 45'),
(gen_random_uuid(), 'block-c', 'T&H Hightech Close House', 20000, 'Week 45');

-- 4. Seed Bids (Linked to Blocks)
INSERT INTO contract_bids (id, block_id, middleman_name, bid_price, status) VALUES
(gen_random_uuid(), 'block-b', 'Best Broiler Traders Enterprise', 4.35, 'pending'),
(gen_random_uuid(), 'block-b', 'Rahman Broiler Collection', 4.40, 'pending'),
(gen_random_uuid(), 'block-c', 'Perak Independent Broiler Link Enterprise', 4.55, 'won'),
(gen_random_uuid(), 'block-c', 'Heng Lim Trading', 4.45, 'lost');