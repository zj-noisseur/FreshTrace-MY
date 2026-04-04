-- Clear only contract data
TRUNCATE contract_signatures, contract_bids, contract_pledges, contract_blocks RESTART IDENTITY CASCADE;

-- Re-seed blocks (A, B, C)
INSERT INTO contract_blocks (id, districts, target_volume, current_volume, desired_price, pickup_weeks, status, creator, terms, markers) VALUES
('block-a', '["Kerian", "Selama"]'::jsonb, 50000, 15000, 4.20, '["Week 42", "Week 43"]'::jsonb, 'funding', 'Leelim Poultry Enterprise', 'Delivery to Ipoh collection point weekly.', '[{"lng": 100.46, "lat": 5.01}, {"lng": 100.69, "lat": 5.22}]'::jsonb),
('block-b', '["Manjung"]'::jsonb, 100000, 40000, 4.30, '["Week 44"]'::jsonb, 'funding', 'DLH Farm Sdn. Bhd', 'Delivery direct to processing plant.', '[{"lng": 100.66, "lat": 4.29}, {"lng": 100.69, "lat": 4.21}]'::jsonb),
('block-c', '["Hilir Perak"]'::jsonb, 40000, 40000, 4.40, '["Week 45"]'::jsonb, 'pending_signature', 'Ng Kean Lee', 'Standard Grade A Only, Farm-Gate Pickup', '[{"lng": 101.02, "lat": 4.00}, {"lng": 100.95, "lat": 3.98}]'::jsonb);

-- Re-seed pledges: only 1 farmer for block A and B, keep block C as original
INSERT INTO contract_pledges (id, block_id, farmer_name, amount, pref_date) VALUES
(gen_random_uuid(), 'block-a', 'Leelim Poultry Enterprise', 15000, 'Week 42'),
(gen_random_uuid(), 'block-b', 'DLH Farm Sdn. Bhd', 40000, 'Week 44'),
(gen_random_uuid(), 'block-c', 'Ng Kean Lee', 20000, 'Week 45'),
(gen_random_uuid(), 'block-c', 'T&H Hightech Close House', 20000, 'Week 45');

-- Re-seed bids: keep block C bids, remove block B bids for now
INSERT INTO contract_bids (id, block_id, middleman_name, bid_price, status) VALUES
(gen_random_uuid(), 'block-c', 'Perak Independent Broiler Link Enterprise', 4.55, 'won'),
(gen_random_uuid(), 'block-c', 'Heng Lim Trading', 4.45, 'lost');