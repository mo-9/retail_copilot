import os
import urllib.request

# 1. Create directories
os.makedirs("data", exist_ok=True)
os.makedirs("docs", exist_ok=True)

# 2. Download Northwind SQLite Database
db_url = "https://raw.githubusercontent.com/jpwhite3/northwind-SQLite3/main/dist/northwind.db"
db_path = "data/northwind.sqlite"

if not os.path.exists(db_path):
    print("Downloading Northwind database...")
    urllib.request.urlretrieve(db_url, db_path)
    print("Database downloaded successfully.")
else:
    print("Database already exists.")

# 3. Create Markdown Documents
docs_content = {
    "docs/marketing_calendar.md": """# Northwind Marketing Calendar (1997)
## Summer Beverages 1997
- Dates: 1997-06-01 to 1997-06-30
- Notes: Focus on Beverages and Condiments.
## Winter Classics 1997
- Dates: 1997-12-01 to 1997-12-31
- Notes: Push Dairy Products and Confections for holiday gifting.""",

    "docs/kpi_definitions.md": """# KPI Definitions
## Average Order Value (AOV)
- AOV = SUM(UnitPrice * Quantity * (1 - Discount)) / COUNT(DISTINCT OrderID)
## Gross Margin
- GM = SUM((UnitPrice - CostOfGoods) * Quantity * (1 - Discount))
- If cost is missing, approximate with category-level average (CostOfGoods approx 0.7 * UnitPrice).""",

    "docs/catalog.md": """# Catalog Snapshot
- Categories include Beverages, Condiments, Confections, Dairy Products, Grains/Cereals, Meat/Poultry, Produce, Seafood.
- Products map to categories as in the Northwind DB.""",

    "docs/product_policy.md": """# Returns & Policy
- Perishables (Produce, Seafood, Dairy): 3–7 days.
- Beverages unopened: 14 days; opened: no returns.
- Non-perishables: 30 days."""
}

print("Creating documentation files...")
for path, content in docs_content.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Created {path}")

print("\n✅ Setup Complete! Data and Docs are ready.")