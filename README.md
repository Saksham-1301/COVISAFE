# COVISAFE

A vaccination centre management system built in Python with MySQL.
Supports two roles:
- **Programmer/Admin** — add, update, or delete vaccination centre records
- **User** — register for first dose, second dose, or booster based on pincode

## Requirements
- Python 3
- MySQL server running locally
- `mysql-connector-python` (`pip install mysql-connector-python`)

## Setup
1. Create a MySQL database named `covid`
2. Update `DB_CONFIG` in `covisafe.py` with your MySQL credentials
3. Run: `python covisafe.py`

## Usage
On launch, choose:
- `P` — Programmer login (manage centre records)
- `U` — User (register for a vaccine dose)
- `L` — Leave
