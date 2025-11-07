import pandas as pd

# Load the final output
df = pd.read_csv('Journey_with_sales_quantity.csv')

print("=" * 60)
print("FINAL OUTPUT VERIFICATION")
print("=" * 60)

print(f"\nTotal rows: {len(df)}")
print(f"Rows with sales > 0: {len(df[df['sales'] > 0])}")
print(f"Rows with sales = 0: {len(df[df['sales'] == 0])}")

print(f"\nTotal sales: ${df['sales'].sum():,.2f}")
print(f"Total quantity: {df['quantity'].sum():,.0f}")

print("\n" + "=" * 60)
print("SAMPLE ROWS WITH SALES > 0:")
print("=" * 60)
sample_with_sales = df[df['sales'] > 0][['Email Content Name', 'sales', 'quantity']].head(10)
for idx, row in sample_with_sales.iterrows():
    print(f"\n{row['Email Content Name'][:60]}...")
    print(f"  Sales: ${row['sales']:,.2f} | Quantity: {row['quantity']:,.0f}")

print("\n" + "=" * 60)
print("SAMPLE ROWS WITH SALES = 0:")
print("=" * 60)
sample_without_sales = df[df['sales'] == 0][['Email Content Name', 'sales', 'quantity']].head(5)
for idx, row in sample_without_sales.iterrows():
    print(f"\n{row['Email Content Name'][:60]}...")
    print(f"  Sales: ${row['sales']:,.2f} | Quantity: {row['quantity']:,.0f}")

print("\n" + "=" * 60)
print("COLUMNS IN FINAL OUTPUT:")
print("=" * 60)
print(list(df.columns))

