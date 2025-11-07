import pandas as pd
import re
from pathlib import Path

# Configuration
JOURNEY_FILE = "Journey_Oct01-Oct31.xlsx"
RDS_FILE = "RDS_Oct01-Oct31.csv"
JOURNEY_HEADER_ROW = 6  # 0-indexed, so row 7 in Excel
EXCLUDE_KEYWORDS = ["RMM", "MAC", "CDS", "MAG", "Zinio"]

# Output files
JOURNEY_CLEANED = "Journey_Oct01-Oct31_cleaned.xlsx"
JOURNEY_PIVOT = "Journey_Oct01-Oct31_cleaned_pivot.xlsx"
RDS_PIVOT = "RDS_Oct01-Oct31_pivot.xlsx"
FINAL_OUTPUT = "Journey_with_sales_quantity.csv"


def step1_clean_journey_file():
    """
    Step 1: Clean the Journey File
    - Load from row 7 (skip first 6 rows)
    - Remove rows where Email Content Name contains excluded keywords
    """
    print("Step 1: Cleaning Journey file...")
    
    # Load the Journey file, skipping first 6 rows
    df = pd.read_excel(JOURNEY_FILE, header=JOURNEY_HEADER_ROW)
    
    print(f"  Original rows: {len(df)}")
    print(f"  Columns: {list(df.columns)}")
    
    # Check if 'Email Content Name' column exists
    if 'Email Content Name' not in df.columns:
        raise ValueError(f"Column 'Email Content Name' not found. Available columns: {list(df.columns)}")
    
    # Filter out rows containing excluded keywords (case-insensitive)
    mask = df['Email Content Name'].astype(str).str.contains(
        '|'.join(EXCLUDE_KEYWORDS), 
        case=False, 
        na=False, 
        regex=True
    )
    df_cleaned = df[~mask].copy()
    
    print(f"  Rows after cleaning: {len(df_cleaned)}")
    print(f"  Removed {len(df) - len(df_cleaned)} rows")
    
    # Save cleaned file
    df_cleaned.to_excel(JOURNEY_CLEANED, index=False)
    print(f"  Saved: {JOURNEY_CLEANED}")
    
    return df_cleaned


def step2_create_journey_pivot():
    """
    Step 2: Create Pivot Table from Cleaned Journey File
    - Rows: Email Content Name
    - Values: Sum of email metrics
    """
    print("\nStep 2: Creating Journey pivot table...")
    
    # Load cleaned file
    df = pd.read_excel(JOURNEY_CLEANED)
    
    # Define columns to sum (matching actual column names with capital letters)
    value_columns = [
        'Email Sends',
        'Email Deliveries',
        'Email Unique Opens',
        'Email Unique Clicks',
        'Email Unique Unsubscribes'
    ]
    
    # Check which columns exist
    existing_columns = [col for col in value_columns if col in df.columns]
    missing_columns = [col for col in value_columns if col not in df.columns]
    
    if missing_columns:
        print(f"  Warning: Missing columns: {missing_columns}")
    
    if not existing_columns:
        raise ValueError(f"None of the required columns found. Available: {list(df.columns)}")
    
    print(f"  Aggregating columns: {existing_columns}")
    
    # Create pivot table (groupby and sum)
    pivot = df.groupby('Email Content Name')[existing_columns].sum().reset_index()
    
    print(f"  Pivot table rows: {len(pivot)}")
    
    # Save pivot table
    pivot.to_excel(JOURNEY_PIVOT, index=False)
    print(f"  Saved: {JOURNEY_PIVOT}")
    
    return pivot


def step3_create_rds_pivot():
    """
    Step 3: Create Pivot Table from RDS File
    - Filter rows where campaign starts with 'ej' (case-insensitive)
    - Rows: campaign
    - Values: Sum of sales and quantity
    """
    print("\nStep 3: Creating RDS pivot table...")
    
    # Load RDS file (CSV)
    df = pd.read_csv(RDS_FILE)
    
    print(f"  Original rows: {len(df)}")
    print(f"  Columns: {list(df.columns)}")
    
    # Check if required columns exist
    if 'campaign' not in df.columns:
        raise ValueError(f"Column 'campaign' not found. Available columns: {list(df.columns)}")
    
    # Filter rows where campaign starts with 'ej' (case-insensitive)
    df_filtered = df[df['campaign'].astype(str).str.lower().str.startswith('ej')].copy()
    
    print(f"  Rows after filtering (campaign starts with 'ej'): {len(df_filtered)}")
    
    # Define columns to sum (check for both lowercase and capitalized versions)
    value_columns = []
    if 'sales' in df_filtered.columns:
        value_columns.append('sales')
    elif 'Sales' in df_filtered.columns:
        value_columns.append('Sales')

    if 'quantity' in df_filtered.columns:
        value_columns.append('quantity')
    elif 'Quantity' in df_filtered.columns:
        value_columns.append('Quantity')

    existing_columns = value_columns
    missing_columns = []
    if 'sales' not in df_filtered.columns and 'Sales' not in df_filtered.columns:
        missing_columns.append('sales/Sales')
    if 'quantity' not in df_filtered.columns and 'Quantity' not in df_filtered.columns:
        missing_columns.append('quantity/Quantity')
    
    if missing_columns:
        print(f"  Warning: Missing columns: {missing_columns}")
    
    if not existing_columns:
        raise ValueError(f"Required columns not found. Available: {list(df_filtered.columns)}")
    
    # Create pivot table (groupby and sum)
    pivot = df_filtered.groupby('campaign')[existing_columns].sum().reset_index()
    
    print(f"  Pivot table rows: {len(pivot)}")
    
    # Save pivot table
    pivot.to_excel(RDS_PIVOT, index=False)
    print(f"  Saved: {RDS_PIVOT}")
    
    return pivot


def step4_merge_files():
    """
    Step 4: Merge Journey and RDS pivot tables
    - Match campaign codes as exact words (case-sensitive) in Email Content Name
    - Add sales and quantity to Journey data
    """
    print("\nStep 4: Merging files...")
    
    # Load both pivot tables
    journey_df = pd.read_excel(JOURNEY_PIVOT)
    rds_df = pd.read_excel(RDS_PIVOT)
    
    print(f"  Journey pivot rows: {len(journey_df)}")
    print(f"  RDS pivot rows: {len(rds_df)}")
    
    # Initialize sales and quantity columns with zeros
    journey_df['sales'] = 0.0
    journey_df['quantity'] = 0.0
    
    # Determine the actual column names (handle both lowercase and capitalized)
    sales_col = 'Sales' if 'Sales' in rds_df.columns else 'sales'
    quantity_col = 'Quantity' if 'Quantity' in rds_df.columns else 'quantity'

    # Create a dictionary for quick lookup
    rds_dict = {}
    for _, row in rds_df.iterrows():
        campaign = str(row['campaign'])
        rds_dict[campaign] = {
            'sales': row.get(sales_col, 0),
            'quantity': row.get(quantity_col, 0)
        }

    print(f"  Sample campaigns from RDS: {list(rds_dict.keys())[:5]}")
    
    # Match campaigns using exact word matching (case-sensitive)
    matches_found = 0
    matched_campaigns = []

    for idx, row in journey_df.iterrows():
        email_content_name = str(row['Email Content Name'])

        # Try to find exact word matches for each campaign
        for campaign in rds_dict.keys():
            # Use a pattern that matches the campaign as a distinct token
            # Surrounded by non-alphanumeric characters (like _, -, space, etc.) or start/end of string
            # This ensures 'ej123' matches only as a complete token, not as part of 'ej1234'
            pattern = r'(?:^|[^a-zA-Z0-9])' + re.escape(campaign) + r'(?:[^a-zA-Z0-9]|$)'

            if re.search(pattern, email_content_name):
                journey_df.at[idx, 'sales'] = rds_dict[campaign]['sales']
                journey_df.at[idx, 'quantity'] = rds_dict[campaign]['quantity']
                matches_found += 1
                if matches_found <= 5:  # Show first 5 matches for debugging
                    matched_campaigns.append(f"{campaign} -> {email_content_name[:50]}...")
                break  # Stop after first match

    print(f"  Matches found: {matches_found} out of {len(journey_df)}")
    if matched_campaigns:
        print(f"  Sample matches:")
        for match in matched_campaigns:
            print(f"    {match}")

    # Ensure sales and quantity are proper numeric types (fix Excel display issue)
    journey_df['sales'] = pd.to_numeric(journey_df['sales'], errors='coerce').fillna(0.0)
    journey_df['quantity'] = pd.to_numeric(journey_df['quantity'], errors='coerce').fillna(0.0)

    # Save final merged file as CSV
    journey_df.to_csv(FINAL_OUTPUT, index=False)
    print(f"  Saved: {FINAL_OUTPUT}")

    # Also save as Excel with proper number formatting (fixes Excel sum issue)
    excel_output = FINAL_OUTPUT.replace('.csv', '.xlsx')
    with pd.ExcelWriter(excel_output, engine='openpyxl') as writer:
        journey_df.to_excel(writer, index=False, sheet_name='Report')

        # Format sales and quantity columns as numbers
        worksheet = writer.sheets['Report']
        from openpyxl.styles import numbers, Font, PatternFill, Alignment

        # Get column indices for numeric columns
        numeric_columns = {}
        for col_name in journey_df.columns:
            if journey_df[col_name].dtype in ['int64', 'float64']:
                numeric_columns[col_name] = journey_df.columns.get_loc(col_name) + 1

        sales_col_idx = journey_df.columns.get_loc('sales') + 1
        quantity_col_idx = journey_df.columns.get_loc('quantity') + 1

        # Format data rows
        for row in range(2, len(journey_df) + 2):
            # Format sales as number with 2 decimals
            cell_sales = worksheet.cell(row=row, column=sales_col_idx)
            cell_sales.number_format = '0.00'
            if cell_sales.value is not None:
                cell_sales.value = float(cell_sales.value)

            # Format quantity as integer
            cell_qty = worksheet.cell(row=row, column=quantity_col_idx)
            cell_qty.number_format = '0'
            if cell_qty.value is not None:
                cell_qty.value = float(cell_qty.value)

        # Add Grand Total row
        total_row = len(journey_df) + 2

        # Add "GRAND TOTAL" label in first column
        total_label_cell = worksheet.cell(row=total_row, column=1)
        total_label_cell.value = "GRAND TOTAL"
        total_label_cell.font = Font(bold=True, size=12)
        total_label_cell.fill = PatternFill(start_color="FFD966", end_color="FFD966", fill_type="solid")
        total_label_cell.alignment = Alignment(horizontal='center', vertical='center')

        # Calculate and add totals for each numeric column
        for col_name, col_idx in numeric_columns.items():
            total_cell = worksheet.cell(row=total_row, column=col_idx)
            total_value = journey_df[col_name].sum()
            total_cell.value = float(total_value)
            total_cell.font = Font(bold=True, size=11)
            total_cell.fill = PatternFill(start_color="FFD966", end_color="FFD966", fill_type="solid")
            total_cell.alignment = Alignment(horizontal='right', vertical='center')

            # Format based on column type
            if col_name == 'sales':
                total_cell.number_format = '0.00'
            elif col_name in ['quantity', 'Email Sends', 'Email Deliveries', 'Email Unique Opens',
                               'Email Unique Clicks', 'Email Unique Unsubscribes']:
                total_cell.number_format = '0'
            else:
                total_cell.number_format = '0.00'

        # Format non-numeric columns in total row
        for col_idx in range(1, len(journey_df.columns) + 1):
            if col_idx not in numeric_columns.values():
                cell = worksheet.cell(row=total_row, column=col_idx)
                cell.fill = PatternFill(start_color="FFD966", end_color="FFD966", fill_type="solid")
                cell.font = Font(bold=True)

    print(f"  Saved Excel (RECOMMENDED): {excel_output}")
    print(f"  ⚠️  Use the Excel file to avoid Excel sum display issues!")
    print(f"  ✅  Grand Total row added at the bottom!")

    return journey_df


def main():
    """
    Main function to run all steps
    """
    print("=" * 60)
    print("Starting Report Processing Pipeline")
    print("=" * 60)
    
    try:
        # Step 1: Clean Journey file
        step1_clean_journey_file()
        
        # Step 2: Create Journey pivot table
        step2_create_journey_pivot()
        
        # Step 3: Create RDS pivot table
        step3_create_rds_pivot()
        
        # Step 4: Merge files
        step4_merge_files()
        
        print("\n" + "=" * 60)
        print("Pipeline completed successfully!")
        print("=" * 60)
        print("\nGenerated files:")
        print(f"  1. {JOURNEY_CLEANED}")
        print(f"  2. {JOURNEY_PIVOT}")
        print(f"  3. {RDS_PIVOT}")
        print(f"  4. {FINAL_OUTPUT}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())

