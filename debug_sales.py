import pandas as pd

print("=" * 80)
print("SALES VERIFICATION SCRIPT")
print("=" * 80)

# Check RDS source
print("\n1. RDS SOURCE FILE:")
rds = pd.read_csv('RDS_Oct01-Oct31.csv')
rds_filtered = rds[rds['campaign'].str.startswith('ej', na=False)]
print(f"   Filtered rows (campaign starts with 'ej'): {len(rds_filtered)}")
print(f"   Total Sales (before pivot): ${rds_filtered['Sales'].sum():.2f}")
print(f"   Total Quantity (before pivot): {rds_filtered['quantity'].sum()}")

# Check RDS pivot
print("\n2. RDS PIVOT (from CLI script):")
rds_pivot_cli = pd.read_excel('RDS_Oct01-Oct31_pivot.xlsx')
print(f"   Pivot rows: {len(rds_pivot_cli)}")
print(f"   Total Sales: ${rds_pivot_cli['Sales'].sum():.2f}")
print(f"   Total Quantity: {rds_pivot_cli['quantity'].sum()}")

# Check final merged (CLI)
print("\n3. FINAL MERGED (from CLI script):")
final_cli = pd.read_csv('Journey_with_sales_quantity.csv')
print(f"   Total rows: {len(final_cli)}")
print(f"   Matched rows: {len(final_cli[final_cli['sales'] > 0])}")
print(f"   Total Sales: ${final_cli['sales'].sum():.2f}")
print(f"   Total Quantity: {final_cli['quantity'].sum():.0f}")

# Check final merged (Web App)
print("\n4. FINAL MERGED (from Web App):")
import os
import glob

# Find the most recent job folder
output_dirs = glob.glob('backend/outputs/*')
if output_dirs:
    latest_dir = max(output_dirs, key=os.path.getctime)
    final_web = pd.read_csv(f'{latest_dir}/final_merged.csv')
    print(f"   Job ID: {os.path.basename(latest_dir)}")
    print(f"   Total rows: {len(final_web)}")
    print(f"   Matched rows: {len(final_web[final_web['sales'] > 0])}")
    print(f"   Total Sales: ${final_web['sales'].sum():.2f}")
    print(f"   Total Quantity: {final_web['quantity'].sum():.0f}")
    
    # Compare
    print("\n5. COMPARISON:")
    print(f"   CLI vs Web App sales match: {final_cli['sales'].sum() == final_web['sales'].sum()}")
    print(f"   CLI vs Web App quantity match: {final_cli['quantity'].sum() == final_web['quantity'].sum()}")
    
    # Detailed sales breakdown
    print("\n6. DETAILED SALES BREAKDOWN (Web App):")
    sales_by_row = final_web[final_web['sales'] > 0][['Email Content Name', 'sales', 'quantity']].copy()
    sales_by_row = sales_by_row.sort_values('sales', ascending=False)
    print(f"\n   Top 10 by sales:")
    print(sales_by_row.head(10).to_string(index=False))
    
    print(f"\n   Sum of all individual sales values:")
    print(f"   ${sales_by_row['sales'].sum():.2f}")
    
    # Check for any data type issues
    print("\n7. DATA TYPE CHECK:")
    print(f"   Sales dtype: {final_web['sales'].dtype}")
    print(f"   Quantity dtype: {final_web['quantity'].dtype}")
    print(f"   Any NaN in sales: {final_web['sales'].isna().any()}")
    print(f"   Any NaN in quantity: {final_web['quantity'].isna().any()}")
    
    # Manual sum
    print("\n8. MANUAL CALCULATION:")
    manual_sum = 0
    for val in final_web['sales']:
        manual_sum += val
    print(f"   Manual sum of sales: ${manual_sum:.2f}")
    print(f"   Pandas sum of sales: ${final_web['sales'].sum():.2f}")
    print(f"   Difference: ${abs(manual_sum - final_web['sales'].sum()):.10f}")

else:
    print("   No web app output found")

print("\n" + "=" * 80)
print("VERIFICATION COMPLETE")
print("=" * 80)

