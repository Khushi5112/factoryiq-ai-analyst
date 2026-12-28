import random
from datetime import date, timedelta

import duckdb
import pandas as pd

random.seed(7)

names = ["Welder-1", "Welder-2", "Painter-1", "Painter-2", "Assembler-1", "Assembler-2", "Packer-1", "Packer-2"]
lines = ["Welding", "Welding", "Painting", "Painting", "Assembly", "Assembly", "Packing", "Packing"]
cycle = [45, 45, 60, 60, 90, 90, 20, 20]
robots = pd.DataFrame({"robot_id": range(1, 9), "robot_name": names,
                       "line": lines, "ideal_cycle_sec": cycle})

production, downtime = [], []
day = date(2026, 10, 1)
while day <= date(2026, 12, 26):
    for shift in ["Morning", "Evening", "Night"]:
        for r in range(8):
            stop = 0
            if random.random() < (0.35 if r == 2 else 0.15):
                stop = random.randint(10, 120)
                reason = random.choice(["Motor fault", "Sensor error", "Material shortage", "Changeover"])
                downtime.append((day, shift, r + 1, reason, stop))
            units = int((480 - stop) * 60 / cycle[r] * random.uniform(0.75, 0.95))
            bad_rate = 0.05 if shift == "Night" else 0.02
            bad = int(units * bad_rate * random.uniform(0.5, 1.5))
            production.append((day, shift, r + 1, 480, units, bad))
    day += timedelta(days=1)

production = pd.DataFrame(production, columns=["prod_date", "shift", "robot_id",
                          "planned_minutes", "total_units", "defective_units"])
downtime = pd.DataFrame(downtime, columns=["prod_date", "shift", "robot_id", "reason", "minutes"])
maintenance = pd.DataFrame({
    "robot_id": range(1, 9),
    "last_service": [date(2026, 12, 27) - timedelta(days=random.randint(20, 100)) for _ in range(8)],
})
maintenance["next_due"] = maintenance["last_service"].map(lambda d: d + timedelta(days=60))

con = duckdb.connect("factory.duckdb")
for name, frame in [("robots", robots), ("production", production),
                    ("downtime", downtime), ("maintenance", maintenance)]:
    con.register("temp", frame)
    types = "* REPLACE (CAST(prod_date AS DATE) AS prod_date)" if "prod_date" in frame else "*"
    if name == "maintenance":
        types = "robot_id, CAST(last_service AS DATE) AS last_service, CAST(next_due AS DATE) AS next_due"
    con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT {types} FROM temp")
    con.unregister("temp")
    print(name, len(frame))

print("\nTop downtime robots:")
print(con.sql("""SELECT r.robot_name, SUM(d.minutes) AS minutes
FROM downtime d JOIN robots r USING (robot_id)
GROUP BY r.robot_name ORDER BY minutes DESC LIMIT 3"""))
con.close()
