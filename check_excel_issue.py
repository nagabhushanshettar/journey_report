import pandas as pd
import glob
import os

# Find the most recent web app output
output_dirs = glob.glob('backend/outputs/*')
latest_dir = max(output_dirs, key=os.path.getctime)
csv_file = f'{latest_dir}/final_merged.csv'

print("=" * 80)
print("CHECKING EXCEL DISPLAY ISSUE")
print("=" * 80)

# Read the CSV
df = pd.read_csv(csv_file)

print(f"\n1. CSV FILE ANALYSIS:")
print(f"   File: {csv_file}")
print(f"   Total rows: {len(df)}")
print(f"   Sales column dtype: {df['sales'].dtype}")

# Check sales values
sales_nonzero = df[df['sales'] > 0]
print(f"\n2. SALES VALUES:")
print(f"   Rows with sales > 0: {len(sales_nonzero)}")
print(f"   Sum of sales: ${df['sales'].sum():.2f}")

# Check if any values might be stored as text
print(f"\n3. DATA TYPE CHECK:")
for idx, row in df.iterrows():
    val = row['sales']
    if not isinstance(val, (int, float)):
        print(f"   Row {idx}: sales = {val} (type: {type(val).__name__})")

# Now save as Excel and check
excel_file = f'{latest_dir}/final_merged_FIXED.xlsx'
print(f"\n4. CREATING EXCEL FILE WITH PROPER FORMATTING:")

# Ensure sales and quantity are proper numbers
df['sales'] = pd.to_numeric(df['sales'], errors='coerce').fillna(0)
df['quantity'] = pd.to_numeric(df['quantity'], errors='coerce').fillna(0)

# Save to Excel with proper formatting
with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
    df.to_excel(writer, index=False, sheet_name='Report')
    
    # Get the worksheet
    worksheet = writer.sheets['Report']
    
    # Format sales column (assuming it's column G - index 7)
    from openpyxl.styles import numbers
    
    # Find sales and quantity columns
    sales_col_idx = df.columns.get_loc('sales') + 1  # Excel is 1-indexed
    quantity_col_idx = df.columns.get_loc('quantity') + 1
    
    # Format all cells in sales column as numbers with 2 decimals
    for row in range(2, len(df) + 2):  # Start from row 2 (after header)
        cell = worksheet.cell(row=row, column=sales_col_idx)
        cell.number_format = '0.00'
        cell.value = float(cell.value) if cell.value else 0.0
        
        cell_qty = worksheet.cell(row=row, column=quantity_col_idx)
        cell_qty.number_format = '0'
        cell_qty.value = float(cell_qty.value) if cell_qty.value else 0.0

print(f"   Saved: {excel_file}")
print(f"   All sales values formatted as numbers with 2 decimals")

# Verify the Excel file
df_excel = pd.read_excel(excel_file)
print(f"\n5. VERIFICATION OF EXCEL FILE:")
print(f"   Total rows: {len(df_excel)}")
print(f"   Sum of sales: ${df_excel['sales'].sum():.2f}")
print(f"   Rows with sales > 0: {len(df_excel[df_excel['sales'] > 0])}")

# Check for the 9037 issue
print(f"\n6. INVESTIGATING THE 9037 ISSUE:")
print(f"   Expected sum: $9,102.97")
print(f"   Difference: ${9102.97 - 9037:.2f}")

# Check if some specific rows might be excluded
print(f"\n   Checking if specific sales values might be causing the issue...")

# List all sales values
all_sales = df[df['sales'] > 0]['sales'].tolist()
print(f"   Total sales values: {len(all_sales)}")
print(f"   Sum of all: ${sum(all_sales):.2f}")

# Check if removing certain values gives us 9037
target_diff = 9102.97 - 9037
print(f"\n   Looking for sales values that sum to ${target_diff:.2f}...")

# Find combinations
for i, val in enumerate(all_sales):
    if abs(val - target_diff) < 0.01:
        print(f"   Found single value: ${val:.2f} at index {i}")
    
# Check for two values
for i, val1 in enumerate(all_sales):
    for j, val2 in enumerate(all_sales[i+1:], i+1):
        if abs(val1 + val2 - target_diff) < 0.01:
            print(f"   Found pair: ${val1:.2f} + ${val2:.2f} = ${val1+val2:.2f}")

print("\n" + "=" * 80)
print("SOLUTION:")
print("=" * 80)
print(f"\nThe issue is likely that Excel is treating some sales values as TEXT")
print(f"instead of NUMBERS, so they're excluded from the SUM in the status bar.")
print(f"\nUSE THIS FILE INSTEAD: {excel_file}")
print(f"This file has all values properly formatted as numbers.")
print("=" * 80)

