-- ============================================================================
-- Demonstration Seed Data for spare_parts_ai_planner
-- NOTE: All seeded rows are clearly marked with is_demo_data = TRUE or
-- data_source = 'demonstration'. For full 120-day ML training history and
-- precomputed Scikit-learn predictions, you can also run:
--   python backend/database/seed.py
-- ============================================================================

USE spare_parts_ai_planner;

-- 1. Demonstration Users (passwords hashed with Werkzeug scrypt/pbkdf2 via seed.py;
-- placeholder hashes below should be replaced or created via /api/auth/register or seed.py)
INSERT IGNORE INTO users (username, email, password_hash, full_name, role, department) VALUES
('admin', 'admin@plantai.demo', 'pbkdf2:sha256:600000$demo$6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b', 'Arjun Mehta', 'admin', 'Plant Operations'),
('engineer', 'engineer@plantai.demo', 'pbkdf2:sha256:600000$demo$6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b', 'Priya Nair', 'engineer', 'Reliability Engineering'),
('inventory', 'inventory@plantai.demo', 'pbkdf2:sha256:600000$demo$6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b', 'Rohan Kulkarni', 'inventory_manager', 'Spare Parts Warehouse');

-- 2. Demonstration Machines (12 machines across varied conditions)
INSERT IGNORE INTO machines (
    machine_code, name, machine_type, department, location, manufacturer, model_number,
    installation_date, operating_hours, rated_service_interval_hours, hours_since_last_maintenance,
    last_maintenance_date, next_scheduled_maintenance, condition_status, operational_status,
    criticality_level, calculated_priority, priority_score, priority_explanation, is_demo_data
) VALUES
('MCH-101', 'CNC Vertical Mill #1', 'CNC Machining Center', 'Machining', 'Bay A - Line 1', 'Haas', 'VF-4SS', '2021-03-15', 12450.00, 2000.00, 2240.00, DATE_SUB(CURDATE(), INTERVAL 140 DAY), DATE_ADD(CURDATE(), INTERVAL 5 DAY), 'Poor', 'Running', 'Critical', 'Critical', 87.84, 'Service interval exceeded at 112%; Reported condition is Poor; 1 breakdown event in last 180 days; Asset criticality rated Critical.', TRUE),
('MCH-102', 'CNC Turning Lathe #2', 'CNC Lathe', 'Machining', 'Bay A - Line 2', 'DMG MORI', 'NLX-2500', '2022-06-10', 8320.00, 2000.00, 1120.00, DATE_SUB(CURDATE(), INTERVAL 48 DAY), DATE_ADD(CURDATE(), INTERVAL 22 DAY), 'Good', 'Running', 'High', 'Low', 16.49, 'Operating within normal parameters (56% interval used, condition Good).', TRUE),
('MCH-103', 'Hydraulic Press 400T', 'Hydraulic Press', 'Forming', 'Bay B - Line 1', 'Schuler', 'HP-400', '2019-11-01', 18900.00, 1500.00, 1780.00, DATE_SUB(CURDATE(), INTERVAL 165 DAY), DATE_ADD(CURDATE(), INTERVAL 2 DAY), 'Critical', 'Down', 'Critical', 'Critical', 100.00, 'Service interval exceeded at 119%; Reported condition is Critical; Operational status is Down; 2 breakdown events in last 180 days.', TRUE),
('MCH-104', 'Robotic Spot Welder R1', 'Robotic Welder', 'Assembly', 'Bay C - Cell 1', 'FANUC', 'R-2000iC', '2023-01-20', 6400.00, 2500.00, 2150.00, DATE_SUB(CURDATE(), INTERVAL 95 DAY), DATE_ADD(CURDATE(), INTERVAL 8 DAY), 'Fair', 'Running', 'High', 'High', 56.00, 'High interval utilization (86%); Reported condition is Fair; Asset criticality rated High.', TRUE),
('MCH-105', 'Rotary Screw Compressor A', 'Air Compressor', 'Utilities', 'Utility Room 1', 'Atlas Copco', 'GA-90', '2018-08-12', 21500.00, 3000.00, 980.00, DATE_SUB(CURDATE(), INTERVAL 32 DAY), DATE_ADD(CURDATE(), INTERVAL 30 DAY), 'Optimal', 'Running', 'Critical', 'Low', 4.78, 'Operating within normal parameters (33% interval used, condition Optimal).', TRUE),
('MCH-106', 'Main Assembly Conveyor', 'Conveyor System', 'Assembly', 'Bay C - Spine', 'Siemens/Dorner', 'CV-880', '2020-05-18', 15200.00, 2000.00, 1920.00, DATE_SUB(CURDATE(), INTERVAL 110 DAY), DATE_ADD(CURDATE(), INTERVAL 3 DAY), 'Fair', 'Running', 'High', 'High', 57.12, 'Approaching service limit (96%); Reported condition is Fair; Asset criticality rated High.', TRUE),
('MCH-107', 'Injection Molder IM-07', 'Injection Molding', 'Plastics', 'Bay D - Line 1', 'Arburg', '570A', '2021-09-09', 9700.00, 1800.00, 1690.00, DATE_SUB(CURDATE(), INTERVAL 88 DAY), DATE_ADD(CURDATE(), INTERVAL 6 DAY), 'Poor', 'Under Maintenance', 'Medium', 'High', 61.00, 'High interval utilization (94%); Reported condition is Poor; Operational status is Under Maintenance.', TRUE),
('MCH-108', 'Boiler Feed Pump P2', 'Centrifugal Pump', 'Utilities', 'Boiler House', 'Grundfos', 'CR-95', '2020-02-14', 14100.00, 2200.00, 620.00, DATE_SUB(CURDATE(), INTERVAL 24 DAY), DATE_ADD(CURDATE(), INTERVAL 15 DAY), 'Good', 'Running', 'High', 'Low', 12.75, 'Operating within normal parameters (28% interval used, condition Good).', TRUE),
('MCH-109', 'Overhead Bridge Crane 15T', 'Overhead Crane', 'Logistics', 'Bay B - Overhead', 'Konecranes', 'CXT-15', '2023-04-02', 5100.00, 1500.00, 450.00, DATE_SUB(CURDATE(), INTERVAL 21 DAY), DATE_ADD(CURDATE(), INTERVAL 28 DAY), 'Optimal', 'Running', 'Medium', 'Low', 3.60, 'Operating within normal parameters (30% interval used, condition Optimal).', TRUE),
('MCH-110', 'Automated Packaging Line', 'Packaging Machine', 'Packaging', 'Bay E - Endline', 'Bosch', 'PK-320', '2021-07-22', 11300.00, 1800.00, 1850.00, DATE_SUB(CURDATE(), INTERVAL 130 DAY), DATE_ADD(CURDATE(), INTERVAL 10 DAY), 'Fair', 'Running', 'Medium', 'High', 58.00, 'Service interval exceeded at 103%; Reported condition is Fair; 1 breakdown event in last 180 days.', TRUE),
('MCH-111', 'Induction Heat Furnace', 'Heat Treatment', 'Metallurgy', 'Bay F - Zone 2', 'Inductotherm', 'IH-500', '2019-04-11', 16800.00, 2000.00, 2120.00, DATE_SUB(CURDATE(), INTERVAL 152 DAY), DATE_ADD(CURDATE(), INTERVAL 4 DAY), 'Poor', 'Running', 'Critical', 'Critical', 87.84, 'Service interval exceeded at 106%; Reported condition is Poor; 1 breakdown event in last 180 days.', TRUE),
('MCH-112', 'Chiller Cooling Unit C1', 'Industrial Chiller', 'Utilities', 'Roof Plant East', 'Trane', 'CGAM-120', '2021-12-01', 10400.00, 2400.00, 790.00, DATE_SUB(CURDATE(), INTERVAL 35 DAY), DATE_ADD(CURDATE(), INTERVAL 20 DAY), 'Good', 'Idle', 'Low', 'Low', 10.16, 'Operating within normal parameters (33% interval used, condition Good).', TRUE);

-- 3. Demonstration Spare Parts (32 parts across 8 industrial categories)
INSERT IGNORE INTO spare_parts (
    part_number, name, category, description, unit_of_measure, current_stock,
    minimum_stock, reorder_point, maximum_stock, unit_cost, lead_time_days,
    supplier_name, warehouse_location, compatible_machine_type, is_demo_data
) VALUES
('SP-1001', 'SKF Deep Groove Ball Bearing 6208', 'Bearings', 'Industrial bearings replacement for CNC Machining Center', 'pcs', 12, 15, 22, 80, 34.50, 5, 'SKF Industrial Supply', 'Rack-1-Bin-1', 'CNC Machining Center', TRUE),
('SP-1002', 'Timken Tapered Roller Bearing 30210', 'Bearings', 'Industrial tapered roller bearing for Hydraulic Press', 'pcs', 8, 10, 16, 60, 58.00, 7, 'Timken Bearings Co.', 'Rack-1-Bin-2', 'Hydraulic Press', TRUE),
('SP-1003', 'Spindle Angular Contact Bearing 7014C', 'Bearings', 'Precision spindle bearing for CNC Machining Center', 'pcs', 5, 6, 10, 30, 145.00, 10, 'NSK Precision', 'Rack-1-Bin-3', 'CNC Machining Center', TRUE),
('SP-1004', 'Pillow Block Bearing Unit UCP208', 'Bearings', 'Mounted bearing unit for Conveyor System', 'pcs', 28, 10, 15, 50, 42.00, 5, 'SKF Industrial Supply', 'Rack-1-Bin-4', 'Conveyor System', TRUE),
('SP-2001', 'High-Pressure Hydraulic Hose 3/4 in', 'Hydraulics', 'Reinforced hydraulic hose assembly', 'pcs', 9, 12, 18, 60, 64.00, 4, 'Parker Hannifin', 'Rack-2-Bin-1', 'Hydraulic Press', TRUE),
('SP-2002', 'Vickers Proportional Solenoid Valve', 'Hydraulics', 'Proportional pressure control valve', 'pcs', 4, 4, 7, 20, 310.00, 12, 'Eaton Hydraulics', 'Rack-2-Bin-2', 'Hydraulic Press', TRUE),
('SP-2003', 'Hydraulic Piston Seal Kit 120mm', 'Hydraulics', 'Heavy-duty cylinder seal rebuild kit', 'pcs', 7, 8, 14, 45, 78.50, 6, 'Parker Hannifin', 'Rack-2-Bin-3', 'Hydraulic Press', TRUE),
('SP-2004', 'Hydraulic Return Line Filter Element', 'Filters & Seals', '10-micron hydraulic return filter element', 'pcs', 22, 15, 25, 90, 29.00, 3, 'Donaldson Filtration', 'Rack-2-Bin-4', 'Hydraulic Press', TRUE),
('SP-2005', 'Gear Pump Cartridge 45cc', 'Hydraulics', 'Fixed displacement gear pump cartridge', 'pcs', 6, 4, 8, 20, 420.00, 14, 'Bosch Rexroth', 'Rack-3-Bin-1', 'Injection Molding', TRUE),
('SP-3001', 'Siemens 3-Phase Contactor 3RT2026', 'Electrical', '25A 3-phase industrial motor contactor', 'pcs', 18, 10, 16, 55, 89.00, 5, 'Siemens Automation', 'Rack-3-Bin-2', 'CNC Machining Center', TRUE),
('SP-3002', 'Variable Frequency Drive Cooling Fan', 'Electrical', '24V chassis cooling blower for VFD cabinet', 'pcs', 6, 8, 12, 40, 52.00, 6, 'ABB Drives Direct', 'Rack-3-Bin-3', 'Conveyor System', TRUE),
('SP-3003', '24VDC Industrial Power Supply 10A', 'Electrical', 'DIN-rail 240W switched-mode power supply', 'pcs', 14, 6, 10, 35, 115.00, 5, 'Phoenix Contact', 'Rack-3-Bin-4', 'Robotic Welder', TRUE),
('SP-3004', 'Thermal Overload Relay 16-24A', 'Electrical', 'Motor overload protection relay', 'pcs', 42, 8, 12, 30, 46.00, 4, 'Schneider Electric', 'Rack-4-Bin-1', 'Air Compressor', TRUE),
('SP-3005', 'Servo Motor Encoder Cable 10m', 'Electrical', 'Shielded feedback cable for servo axis', 'pcs', 5, 5, 9, 25, 138.00, 9, 'FANUC Parts', 'Rack-4-Bin-2', 'Robotic Welder', TRUE),
('SP-4001', 'Festo Pneumatic Cylinder DNC-63-200', 'Pneumatics', 'Double-acting ISO pneumatic cylinder', 'pcs', 9, 6, 10, 30, 168.00, 7, 'Festo Automation', 'Rack-4-Bin-3', 'Packaging Machine', TRUE),
('SP-4002', '5/2 Way Pneumatic Solenoid Valve 24V', 'Pneumatics', 'Directional control air solenoid valve', 'pcs', 11, 10, 15, 50, 54.00, 4, 'SMC Pneumatics', 'Rack-4-Bin-4', 'Packaging Machine', TRUE),
('SP-4003', 'Air Preparation FRL Filter Cartridge', 'Filters & Seals', '5-micron compressed air filter element', 'pcs', 34, 15, 22, 80, 19.50, 3, 'SMC Pneumatics', 'Rack-5-Bin-1', 'Air Compressor', TRUE),
('SP-4004', 'Polyurethane Air Tubing 8mm (100m)', 'Pneumatics', 'Flexible pneumatic line coil', 'pcs', 16, 6, 10, 30, 38.00, 3, 'Festo Automation', 'Rack-5-Bin-2', 'Packaging Machine', TRUE),
('SP-5001', 'Viton Shaft Oil Seal 55x80x10', 'Filters & Seals', 'High-temperature rotary shaft lip seal', 'pcs', 14, 18, 25, 90, 16.00, 4, 'Trelleborg Sealing', 'Rack-5-Bin-3', 'Centrifugal Pump', TRUE),
('SP-5002', 'Mechanical Pump Seal 45mm SiC', 'Filters & Seals', 'Silicon carbide mechanical cartridge seal', 'pcs', 5, 6, 10, 28, 195.00, 8, 'John Crane Seals', 'Rack-5-Bin-4', 'Centrifugal Pump', TRUE),
('SP-5003', 'CNC Coolant Fine Mesh Filter Bag', 'Filters & Seals', '25-micron coolant sump filter bag', 'pcs', 65, 25, 40, 150, 11.50, 3, 'Donaldson Filtration', 'Rack-6-Bin-1', 'CNC Machining Center', TRUE),
('SP-5004', 'Rotary Compressor Air/Oil Separator', 'Filters & Seals', 'Spin-on compressor oil separator element', 'pcs', 7, 5, 8, 24, 210.00, 7, 'Atlas Copco Parts', 'Rack-6-Bin-2', 'Air Compressor', TRUE),
('SP-6001', 'Gates Poly Chain GT Timing Belt', 'Belts & Drives', 'Synchronous carbon-cord drive belt', 'pcs', 10, 12, 18, 50, 92.00, 6, 'Gates Industrial', 'Rack-6-Bin-3', 'Conveyor System', TRUE),
('SP-6002', 'Heavy-Duty Conveyor Roller Chain #60', 'Belts & Drives', 'ANSI #60 riveted roller chain 10ft box', 'pcs', 13, 8, 14, 40, 74.00, 5, 'Renold Chain', 'Rack-6-Bin-4', 'Conveyor System', TRUE),
('SP-6003', 'Jaw Coupling Spider Insert NBR', 'Belts & Drives', 'Elastomer flexible shaft coupling insert', 'pcs', 68, 15, 22, 50, 14.00, 3, 'Lovejoy Couplings', 'Rack-7-Bin-1', 'Centrifugal Pump', TRUE),
('SP-6004', 'V-Belt Set SPB-2240 (Matched Pair)', 'Belts & Drives', 'Matched industrial wedge V-belt pair', 'pcs', 15, 10, 15, 45, 48.00, 4, 'Gates Industrial', 'Rack-7-Bin-2', 'Air Compressor', TRUE),
('SP-7001', 'Inductive Proximity Sensor M12 PNP', 'Sensors & Controls', 'Flush-mount 4mm sensing distance switch', 'pcs', 19, 14, 20, 75, 36.00, 4, 'Omron Automation', 'Rack-7-Bin-3', 'Packaging Machine', TRUE),
('SP-7002', 'PT100 RTD Temperature Probe', 'Sensors & Controls', 'High-temp stainless RTD probe 0-600C', 'pcs', 7, 8, 12, 35, 68.00, 6, 'WIKA Instruments', 'Rack-7-Bin-4', 'Heat Treatment', TRUE),
('SP-7003', 'Pressure Transducer 0-400 Bar 4-20mA', 'Sensors & Controls', 'Hydraulic pressure transmitter 1/4 NPT', 'pcs', 6, 5, 8, 25, 155.00, 8, 'WIKA Instruments', 'Rack-8-Bin-1', 'Hydraulic Press', TRUE),
('SP-7004', 'Safety Light Curtain Emitter Pair', 'Sensors & Controls', 'Type 4 press safety light curtain set', 'pcs', 3, 2, 4, 12, 540.00, 14, 'SICK Sensor', 'Rack-8-Bin-2', 'Hydraulic Press', TRUE),
('SP-8001', 'AC Induction Gearmotor 2.2kW', 'Motors & Actuators', 'Helical inline 400V gearmotor', 'pcs', 4, 3, 5, 15, 620.00, 12, 'SEW-Eurodrive', 'Rack-8-Bin-3', 'Conveyor System', TRUE),
('SP-8002', 'Robotic Welding Torch Neck Assembly', 'Motors & Actuators', 'Water-cooled MIG robotic swan neck', 'pcs', 9, 8, 12, 36, 185.00, 6, 'Fronius Welding', 'Rack-8-Bin-4', 'Robotic Welder', TRUE);

-- 4. Sample Maintenance Records
INSERT IGNORE INTO maintenance_records (
    machine_id, spare_part_id, part_quantity_used, performed_by_user_id,
    maintenance_type, status, scheduled_date, completed_date, operating_hours_at_service,
    downtime_hours, cost, is_breakdown, description, technician_notes, is_demo_data
)
SELECT m.id, p.id, 2, 2, 'Emergency', 'Completed', DATE_SUB(CURDATE(), INTERVAL 18 DAY), DATE_SUB(CURDATE(), INTERVAL 18 DAY), 18820.00, 9.50, 1850.00, TRUE,
       'Main hydraulic cylinder pressure seal failure and emergency overhaul', 'Demonstration maintenance log entry.', TRUE
FROM machines m JOIN spare_parts p ON p.part_number = 'SP-2003'
WHERE m.machine_code = 'MCH-103';

INSERT IGNORE INTO maintenance_records (
    machine_id, spare_part_id, part_quantity_used, performed_by_user_id,
    maintenance_type, status, scheduled_date, completed_date, operating_hours_at_service,
    downtime_hours, cost, is_breakdown, description, technician_notes, is_demo_data
)
SELECT m.id, p.id, 1, 2, 'Corrective', 'Overdue', DATE_SUB(CURDATE(), INTERVAL 5 DAY), NULL, 18900.00, 4.00, 920.00, TRUE,
       'Proportional valve calibration and pressure relief replacement', 'Demonstration maintenance log entry.', TRUE
FROM machines m JOIN spare_parts p ON p.part_number = 'SP-2002'
WHERE m.machine_code = 'MCH-103';

INSERT IGNORE INTO maintenance_records (
    machine_id, spare_part_id, part_quantity_used, performed_by_user_id,
    maintenance_type, status, scheduled_date, completed_date, operating_hours_at_service,
    downtime_hours, cost, is_breakdown, description, technician_notes, is_demo_data
)
SELECT m.id, p.id, 2, 2, 'Preventive', 'Overdue', DATE_SUB(CURDATE(), INTERVAL 3 DAY), NULL, 12450.00, 0.00, 480.00, FALSE,
       '2000-hour spindle lubrication and bearing inspection', 'Demonstration maintenance log entry.', TRUE
FROM machines m JOIN spare_parts p ON p.part_number = 'SP-1003'
WHERE m.machine_code = 'MCH-101';
