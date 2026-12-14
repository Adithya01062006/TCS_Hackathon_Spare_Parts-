"""Idempotent MySQL initialization and demonstration data seeder."""
from __future__ import annotations

import math
import os
import random
import sys
from datetime import date, datetime, timedelta, timezone

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from sqlalchemy import create_engine, text
from app import create_app
from config.settings import build_mysql_uri
from database.db import db
from models import (
    HistoricalDemand,
    InventoryTransaction,
    Machine,
    MaintenanceRecord,
    PurchaseRequest,
    SparePart,
    User,
)
from ai_models import forecast_all_parts, generate_recommendations


DEMO_MACHINES = [
    ("MCH-101", "CNC Vertical Mill #1", "CNC Machining Center", "Machining", "Bay A - Line 1", "Haas", "VF-4SS", 12450, 2000, 2240, 140, "Poor", "Running", "Critical"),
    ("MCH-102", "CNC Turning Lathe #2", "CNC Lathe", "Machining", "Bay A - Line 2", "DMG MORI", "NLX-2500", 8320, 2000, 1120, 48, "Good", "Running", "High"),
    ("MCH-103", "Hydraulic Press 400T", "Hydraulic Press", "Forming", "Bay B - Line 1", "Schuler", "HP-400", 18900, 1500, 1780, 165, "Critical", "Down", "Critical"),
    ("MCH-104", "Robotic Spot Welder R1", "Robotic Welder", "Assembly", "Bay C - Cell 1", "FANUC", "R-2000iC", 6400, 2500, 2150, 95, "Fair", "Running", "High"),
    ("MCH-105", "Rotary Screw Compressor A", "Air Compressor", "Utilities", "Utility Room 1", "Atlas Copco", "GA-90", 21500, 3000, 980, 32, "Optimal", "Running", "Critical"),
    ("MCH-106", "Main Assembly Conveyor", "Conveyor System", "Assembly", "Bay C - Spine", "Siemens/Dorner", "CV-880", 15200, 2000, 1920, 110, "Fair", "Running", "High"),
    ("MCH-107", "Injection Molder IM-07", "Injection Molding", "Plastics", "Bay D - Line 1", "Arburg", "570A", 9700, 1800, 1690, 88, "Poor", "Under Maintenance", "Medium"),
    ("MCH-108", "Boiler Feed Pump P2", "Centrifugal Pump", "Utilities", "Boiler House", "Grundfos", "CR-95", 14100, 2200, 620, 24, "Good", "Running", "High"),
    ("MCH-109", "Overhead Bridge Crane 15T", "Overhead Crane", "Logistics", "Bay B - Overhead", "Konecranes", "CXT-15", 5100, 1500, 450, 21, "Optimal", "Running", "Medium"),
    ("MCH-110", "Automated Packaging Line", "Packaging Machine", "Packaging", "Bay E - Endline", "Bosch", "PK-320", 11300, 1800, 1850, 130, "Fair", "Running", "Medium"),
    ("MCH-111", "Induction Heat Furnace", "Heat Treatment", "Metallurgy", "Bay F - Zone 2", "Inductotherm", "IH-500", 16800, 2000, 2120, 152, "Poor", "Running", "Critical"),
    ("MCH-112", "Chiller Cooling Unit C1", "Industrial Chiller", "Utilities", "Roof Plant East", "Trane", "CGAM-120", 10400, 2400, 790, 35, "Good", "Idle", "Low"),
]

# (part_number, name, category, stock, min, reorder, max, cost, lead_days, supplier, compat_machine, base_daily_demand)
DEMO_PARTS = [
    ("SP-1001", "SKF Deep Groove Ball Bearing 6208", "Bearings", 12, 15, 22, 80, 34.50, 5, "SKF Industrial Supply", "CNC Machining Center", 1.35),
    ("SP-1002", "Timken Tapered Roller Bearing 30210", "Bearings", 8, 10, 16, 60, 58.00, 7, "Timken Bearings Co.", "Hydraulic Press", 0.95),
    ("SP-1003", "Spindle Angular Contact Bearing 7014C", "Bearings", 5, 6, 10, 30, 145.00, 10, "NSK Precision", "CNC Machining Center", 0.45),
    ("SP-1004", "Pillow Block Bearing Unit UCP208", "Bearings", 28, 10, 15, 50, 42.00, 5, "SKF Industrial Supply", "Conveyor System", 0.60),
    ("SP-2001", "High-Pressure Hydraulic Hose 3/4 in", "Hydraulics", 9, 12, 18, 60, 64.00, 4, "Parker Hannifin", "Hydraulic Press", 1.15),
    ("SP-2002", "Vickers Proportional Solenoid Valve", "Hydraulics", 4, 4, 7, 20, 310.00, 12, "Eaton Hydraulics", "Hydraulic Press", 0.30),
    ("SP-2003", "Hydraulic Piston Seal Kit 120mm", "Hydraulics", 7, 8, 14, 45, 78.50, 6, "Parker Hannifin", "Hydraulic Press", 0.70),
    ("SP-2004", "Hydraulic Return Line Filter Element", "Filters & Seals", 22, 15, 25, 90, 29.00, 3, "Donaldson Filtration", "Hydraulic Press", 1.25),
    ("SP-2005", "Gear Pump Cartridge 45cc", "Hydraulics", 6, 4, 8, 20, 420.00, 14, "Bosch Rexroth", "Injection Molding", 0.25),
    ("SP-3001", "Siemens 3-Phase Contactor 3RT2026", "Electrical", 18, 10, 16, 55, 89.00, 5, "Siemens Automation", "CNC Machining Center", 0.65),
    ("SP-3002", "Variable Frequency Drive Cooling Fan", "Electrical", 6, 8, 12, 40, 52.00, 6, "ABB Drives Direct", "Conveyor System", 0.80),
    ("SP-3003", "24VDC Industrial Power Supply 10A", "Electrical", 14, 6, 10, 35, 115.00, 5, "Phoenix Contact", "Robotic Welder", 0.35),
    ("SP-3004", "Thermal Overload Relay 16-24A", "Electrical", 42, 8, 12, 30, 46.00, 4, "Schneider Electric", "Air Compressor", 0.15),
    ("SP-3005", "Servo Motor Encoder Cable 10m", "Electrical", 5, 5, 9, 25, 138.00, 9, "FANUC Parts", "Robotic Welder", 0.40),
    ("SP-4001", "Festo Pneumatic Cylinder DNC-63-200", "Pneumatics", 9, 6, 10, 30, 168.00, 7, "Festo Automation", "Packaging Machine", 0.45),
    ("SP-4002", "5/2 Way Pneumatic Solenoid Valve 24V", "Pneumatics", 11, 10, 15, 50, 54.00, 4, "SMC Pneumatics", "Packaging Machine", 0.85),
    ("SP-4003", "Air Preparation FRL Filter Cartridge", "Filters & Seals", 34, 15, 22, 80, 19.50, 3, "SMC Pneumatics", "Air Compressor", 1.10),
    ("SP-4004", "Polyurethane Air Tubing 8mm (100m)", "Pneumatics", 16, 6, 10, 30, 38.00, 3, "Festo Automation", "Packaging Machine", 0.35),
    ("SP-5001", "Viton Shaft Oil Seal 55x80x10", "Filters & Seals", 14, 18, 25, 90, 16.00, 4, "Trelleborg Sealing", "Centrifugal Pump", 1.45),
    ("SP-5002", "Mechanical Pump Seal 45mm SiC", "Filters & Seals", 5, 6, 10, 28, 195.00, 8, "John Crane Seals", "Centrifugal Pump", 0.45),
    ("SP-5003", "CNC Coolant Fine Mesh Filter Bag", "Filters & Seals", 65, 25, 40, 150, 11.50, 3, "Donaldson Filtration", "CNC Machining Center", 1.90),
    ("SP-5004", "Rotary Compressor Air/Oil Separator", "Filters & Seals", 7, 5, 8, 24, 210.00, 7, "Atlas Copco Parts", "Air Compressor", 0.30),
    ("SP-6001", "Gates Poly Chain GT Timing Belt", "Belts & Drives", 10, 12, 18, 50, 92.00, 6, "Gates Industrial", "Conveyor System", 0.90),
    ("SP-6002", "Heavy-Duty Conveyor Roller Chain #60", "Belts & Drives", 13, 8, 14, 40, 74.00, 5, "Renold Chain", "Conveyor System", 0.55),
    ("SP-6003", "Jaw Coupling Spider Insert NBR", "Belts & Drives", 68, 15, 22, 50, 14.00, 3, "Lovejoy Couplings", "Centrifugal Pump", 0.25),
    ("SP-6004", "V-Belt Set SPB-2240 (Matched Pair)", "Belts & Drives", 15, 10, 15, 45, 48.00, 4, "Gates Industrial", "Air Compressor", 0.60),
    ("SP-7001", "Inductive Proximity Sensor M12 PNP", "Sensors & Controls", 19, 14, 20, 75, 36.00, 4, "Omron Automation", "Packaging Machine", 1.05),
    ("SP-7002", "PT100 RTD Temperature Probe", "Sensors & Controls", 7, 8, 12, 35, 68.00, 6, "WIKA Instruments", "Heat Treatment", 0.75),
    ("SP-7003", "Pressure Transducer 0-400 Bar 4-20mA", "Sensors & Controls", 6, 5, 8, 25, 155.00, 8, "WIKA Instruments", "Hydraulic Press", 0.40),
    ("SP-7004", "Safety Light Curtain Emitter Pair", "Sensors & Controls", 3, 2, 4, 12, 540.00, 14, "SICK Sensor", "Hydraulic Press", 0.15),
    ("SP-8001", "AC Induction Gearmotor 2.2kW", "Motors & Actuators", 4, 3, 5, 15, 620.00, 12, "SEW-Eurodrive", "Conveyor System", 0.20),
    ("SP-8002", "Robotic Welding Torch Neck Assembly", "Motors & Actuators", 9, 8, 12, 36, 185.00, 6, "Fronius Welding", "Robotic Welder", 0.85),
]


def ensure_mysql_database_exists() -> None:
    """Create the MySQL schema database if connecting to a host with CREATE privileges."""
    uri = build_mysql_uri()
    if "/" not in uri:
        return
    base_uri, db_and_query = uri.rsplit("/", 1)
    db_name = db_and_query.split("?")[0]
    query_part = f"?{db_and_query.split('?', 1)[1]}" if "?" in db_and_query else ""
    server_uri = f"{base_uri}/{query_part}"
    engine = create_engine(server_uri)
    with engine.connect() as conn:
        conn.execute(
            text(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        )
        conn.commit()


def seed_demonstration_data(force: bool = False) -> None:
    """Populate all 8 tables with realistic demonstration data and AI outputs."""
    random.seed(42)
    today = date.today()

    if not force and Machine.query.first() is not None:
        print("Database already contains records. Skipping seed (use --force to reseed).")
        return

    if force:
        # Clear in FK-safe order
        from models import DemandPrediction, Recommendation
        PurchaseRequest.query.delete()
        Recommendation.query.delete()
        DemandPrediction.query.delete()
        MaintenanceRecord.query.delete()
        HistoricalDemand.query.delete()
        InventoryTransaction.query.delete()
        SparePart.query.delete()
        Machine.query.delete()
        db.session.commit()

    # 1. Seed demo users
    demo_users = [
        ("admin", "admin@plantai.demo", "Admin@123", "Arjun Mehta", "admin", "Plant Operations"),
        ("engineer", "engineer@plantai.demo", "Engineer@123", "Priya Nair", "engineer", "Reliability Engineering"),
        ("inventory", "inventory@plantai.demo", "Inventory@123", "Rohan Kulkarni", "inventory_manager", "Spare Parts Warehouse"),
    ]
    user_objs = []
    for uname, email, pwd, fname, role, dept in demo_users:
        u = User.query.filter_by(username=uname).first()
        if not u:
            u = User(
                username=uname,
                email=email,
                full_name=fname,
                role=role,
                department=dept,
            )
            u.set_password(pwd)
            db.session.add(u)
        user_objs.append(u)
    db.session.flush()
    primary_user = user_objs[1]

    # 2. Seed 12 Machines
    machines_map: dict[str, Machine] = {}
    for row in DEMO_MACHINES:
        (
            code,
            name,
            m_type,
            dept,
            loc,
            mfg,
            model_num,
            op_hrs,
            interval_hrs,
            since_hrs,
            days_ago,
            cond,
            op_status,
            crit,
        ) = row
        m = Machine(
            machine_code=code,
            name=name,
            machine_type=m_type,
            department=dept,
            location=loc,
            manufacturer=mfg,
            model_number=model_num,
            installation_date=today - timedelta(days=random.randint(600, 2200)),
            operating_hours=op_hrs,
            rated_service_interval_hours=interval_hrs,
            hours_since_last_maintenance=since_hrs,
            last_maintenance_date=today - timedelta(days=days_ago),
            next_scheduled_maintenance=today + timedelta(days=random.randint(5, 35)),
            condition_status=cond,
            operational_status=op_status,
            criticality_level=crit,
            is_demo_data=True,
        )
        db.session.add(m)
        machines_map[code] = m
    db.session.flush()

    # 3. Seed 32 Spare Parts
    parts_list: list[SparePart] = []
    part_base_rates: dict[int, float] = {}
    for idx, row in enumerate(DEMO_PARTS, start=1):
        (
            pnum,
            pname,
            cat,
            stock,
            min_s,
            reorder_p,
            max_s,
            cost,
            lead_d,
            supplier,
            compat,
            base_rate,
        ) = row
        part = SparePart(
            part_number=pnum,
            name=pname,
            category=cat,
            description=f"Industrial {cat.lower()} replacement component compatible with {compat}.",
            unit_of_measure="pcs",
            current_stock=stock,
            minimum_stock=min_s,
            reorder_point=reorder_p,
            maximum_stock=max_s,
            unit_cost=cost,
            lead_time_days=lead_d,
            supplier_name=supplier,
            supplier_contact=f"orders@{supplier.lower().replace(' ', '').replace('.', '')}.example.com",
            warehouse_location=f"Rack-{(idx - 1) // 4 + 1}-Bin-{(idx - 1) % 4 + 1}",
            compatible_machine_type=compat,
            is_demo_data=True,
        )
        db.session.add(part)
        parts_list.append(part)
        db.session.flush()
        part_base_rates[part.id] = base_rate

    # 4. Seed 120 days of Historical Demand per Spare Part (for real ML training)
    hist_days = 120
    for part in parts_list:
        base_rate = part_base_rates[part.id]
        for offset in range(hist_days, 0, -1):
            d = today - timedelta(days=offset)
            dow = d.weekday()
            # Lower consumption on Sunday, slight upward wear trend + monthly PM spike
            weekday_factor = 0.35 if dow == 6 else (0.75 if dow == 5 else 1.1)
            trend_factor = 1.0 + 0.18 * ((hist_days - offset) / hist_days)
            seasonal = 1.0 + 0.15 * math.sin(2 * math.pi * offset / 30.0)
            pm_spike = 1 if (offset % 28 == 0 and random.random() < 0.45) else 0

            lam = max(0.05, base_rate * weekday_factor * trend_factor * seasonal + pm_spike * 1.5)
            # Deterministic-seeded stochastic demand
            qty = max(0, int(round(random.gauss(lam, max(0.25, lam * 0.35)))))
            op_hrs_day = round(random.uniform(14.0, 22.0) * weekday_factor, 2)
            db.session.add(
                HistoricalDemand(
                    spare_part_id=part.id,
                    demand_date=d,
                    quantity_used=qty,
                    machine_operating_hours=op_hrs_day,
                    maintenance_events_count=pm_spike,
                    data_source="demonstration",
                    notes="Demonstration consumption log",
                )
            )

    # 5. Seed Maintenance Records (Completed, Breakdowns, Scheduled, Overdue)
    machine_list = list(machines_map.values())
    maint_templates = [
        ("MCH-103", "Emergency", "Completed", -18, 9.5, 1850.0, True, "Main hydraulic cylinder pressure seal failure and emergency overhaul"),
        ("MCH-103", "Corrective", "Overdue", -5, 4.0, 920.0, True, "Proportional valve calibration and pressure relief replacement"),
        ("MCH-101", "Corrective", "Completed", -32, 6.0, 1240.0, True, "Spindle bearing vibration spike remediation"),
        ("MCH-101", "Preventive", "Overdue", -3, 0.0, 480.0, False, "2000-hour spindle lubrication and bearing inspection"),
        ("MCH-111", "Corrective", "Completed", -24, 7.5, 1460.0, True, "RTD temperature probe failure on zone 2 coil"),
        ("MCH-111", "Preventive", "Scheduled", 4, 0.0, 620.0, False, "Refractory check and thermal sensor calibration"),
        ("MCH-107", "Corrective", "In Progress", -1, 5.5, 1100.0, True, "Hydraulic gear pump pressure drop repair"),
        ("MCH-104", "Preventive", "Completed", -45, 3.0, 510.0, False, "Welding torch neck replacement and encoder harness check"),
        ("MCH-104", "Inspection", "Scheduled", 8, 0.0, 240.0, False, "Robotic joint backlash and axis repeatability inspection"),
        ("MCH-106", "Preventive", "Scheduled", 3, 0.0, 430.0, False, "Conveyor timing belt tensioning and VFD cooling fan check"),
        ("MCH-110", "Corrective", "Completed", -14, 3.5, 590.0, True, "Pneumatic solenoid sticking on carton sealer station"),
        ("MCH-102", "Preventive", "Completed", -48, 2.5, 380.0, False, "Turret alignment and coolant mesh filter replacement"),
        ("MCH-105", "Preventive", "Completed", -32, 2.0, 690.0, False, "Air/oil separator and FRL element scheduled service"),
        ("MCH-108", "Preventive", "Scheduled", 15, 0.0, 410.0, False, "Mechanical shaft seal inspection and vibration check"),
        ("MCH-109", "Inspection", "Completed", -21, 1.5, 290.0, False, "Wire rope and limit switch safety inspection"),
        ("MCH-112", "Preventive", "Scheduled", 20, 0.0, 320.0, False, "Condenser coil cleaning and refrigerant pressure check"),
    ]
    for i, tpl in enumerate(maint_templates):
        m_code, m_type, status, day_off, dt_hrs, cost, is_bd, desc = tpl
        m_obj = machines_map[m_code]
        part_obj = parts_list[i % len(parts_list)]
        sched = today + timedelta(days=day_off)
        comp = sched if status == "Completed" else None
        db.session.add(
            MaintenanceRecord(
                machine_id=m_obj.id,
                spare_part_id=part_obj.id,
                part_quantity_used=random.randint(1, 3) if status == "Completed" else 0,
                performed_by_user_id=primary_user.id,
                maintenance_type=m_type,
                status=status,
                scheduled_date=sched,
                completed_date=comp,
                operating_hours_at_service=m_obj.operating_hours,
                downtime_hours=dt_hrs,
                cost=cost,
                is_breakdown=is_bd,
                description=desc,
                technician_notes="Demonstration maintenance log entry.",
                is_demo_data=True,
            )
        )

    # 6. Seed recent Inventory Transactions
    for i in range(18):
        part = parts_list[i % len(parts_list)]
        tx_type = "OUT" if i % 3 != 0 else "IN"
        qty = random.randint(2, 8)
        prev = part.current_stock + qty if tx_type == "OUT" else max(0, part.current_stock - qty)
        db.session.add(
            InventoryTransaction(
                spare_part_id=part.id,
                machine_id=machine_list[i % len(machine_list)].id if tx_type == "OUT" else None,
                user_id=primary_user.id,
                transaction_type=tx_type,
                quantity=qty,
                previous_stock=prev,
                new_stock=part.current_stock,
                reference_number=f"DEMO-TX-{1001 + i}",
                notes=(
                    "Issued for scheduled/corrective machine maintenance (Demo)"
                    if tx_type == "OUT"
                    else "Supplier replenishment batch received (Demo)"
                ),
                is_demo_data=True,
                transaction_date=datetime.now(timezone.utc) - timedelta(days=i * 2),
            )
        )

    db.session.commit()

    # 7. Seed demonstration Purchase Requests (Engineer -> Admin -> Inventory Manager workflow)
    demo_prs = [
        ("PR-1001", parts_list[2], machines_map["MCH-101"], 6, "Critical", "Pending", "Spindle bearing vibration spike on CNC Mill #1; below minimum stock."),
        ("PR-1002", parts_list[5], machines_map["MCH-103"], 4, "Critical", "Approved", "Hydraulic Press 400T down; proportional solenoid valve replacement needed."),
        ("PR-1003", parts_list[10], machines_map["MCH-106"], 8, "High", "Ordered", "Conveyor VFD cooling fan replenishment per 30-day AI demand forecast."),
    ]
    for pr_num, part_obj, mch_obj, qty, urg, st, reason in demo_prs:
        db.session.add(
            PurchaseRequest(
                request_number=pr_num,
                spare_part_id=part_obj.id,
                machine_id=mch_obj.id,
                requested_by_user_id=primary_user.id,
                approved_by_user_id=user_objs[0].id if st in ("Approved", "Ordered") else None,
                processed_by_user_id=user_objs[2].id if st == "Ordered" else None,
                requested_quantity=qty,
                estimated_cost=round(qty * float(part_obj.unit_cost or 0), 2),
                urgency=urg,
                status=st,
                reason=reason,
                admin_notes="Approved for immediate procurement." if st in ("Approved", "Ordered") else None,
                inventory_notes="PO placed with supplier." if st == "Ordered" else None,
            )
        )
    db.session.commit()

    # 8. Run real Scikit-learn demand forecasts + maintenance prioritization + AI recommendations
    print("Running Scikit-learn demand forecasting across 32 spare parts...")
    forecast_all_parts(persist=True)
    print("Evaluating machine maintenance priorities & generating AI recommendations...")
    generate_recommendations(replace_active=True)
    print("Demonstration data seeding completed successfully.")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Initialize and seed MySQL database.")
    parser.add_argument("--force", action="store_true", help="Clear and reseed demo tables.")
    args = parser.parse_args()

    ensure_mysql_database_exists()
    flask_app = create_app()
    with flask_app.app_context():
        db.create_all()
        seed_demonstration_data(force=args.force)
