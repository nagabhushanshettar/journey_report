import pandas as pd
import re
from pathlib import Path
from typing import List, Dict, Any, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ReportProcessor:
    """Optimized report processor with better memory management and performance"""
    
    def __init__(
        self,
        journey_file: str,
        rds_file: str,
        output_folder: str,
        exclude_keywords: List[str] = None,
        header_row: int = 6
    ):
        self.journey_file = Path(journey_file)
        self.rds_file = Path(rds_file)
        self.output_folder = Path(output_folder)
        self.exclude_keywords = exclude_keywords or ["RMM", "MAC", "CDS", "MAG", "Zinio"]
        self.header_row = header_row
        
        # Output file paths
        self.cleaned_file = self.output_folder / 'journey_cleaned.xlsx'
        self.journey_pivot_file = self.output_folder / 'journey_pivot.xlsx'
        self.rds_pivot_file = self.output_folder / 'rds_pivot.xlsx'
        self.final_file = self.output_folder / 'final_merged.csv'
        
        # Results storage
        self.results = {}
    
    def _normalize_column_name(self, df: pd.DataFrame, possible_names: List[str]) -> str:
        """Find the actual column name from a list of possible names (case-insensitive)"""
        df_columns_lower = {col.lower(): col for col in df.columns}
        for name in possible_names:
            if name.lower() in df_columns_lower:
                return df_columns_lower[name.lower()]
        return None
    
    def _get_columns(self, df: pd.DataFrame, column_mappings: Dict[str, List[str]]) -> Dict[str, str]:
        """Get actual column names from possible variations"""
        result = {}
        for key, possible_names in column_mappings.items():
            actual_name = self._normalize_column_name(df, possible_names)
            if actual_name:
                result[key] = actual_name
        return result
    
    def step1_clean_journey(self) -> pd.DataFrame:
        """
        Step 1: Clean Journey file
        - Load from specified header row
        - Remove rows with excluded keywords
        - Optimize memory usage with categorical dtypes
        """
        logger.info("Step 1: Cleaning Journey file...")
        
        # Load with optimized dtypes
        df = pd.read_excel(self.journey_file, header=self.header_row)
        
        original_rows = len(df)
        logger.info(f"  Original rows: {original_rows}")
        logger.info(f"  Columns: {list(df.columns)}")
        
        # Find Email Content Name column
        email_col = self._normalize_column_name(df, ['Email Content Name', 'email content name'])
        if not email_col:
            raise ValueError(f"Email Content Name column not found. Available: {list(df.columns)}")
        
        # Filter out excluded keywords (optimized with single regex)
        if self.exclude_keywords:
            pattern = '|'.join(self.exclude_keywords)
            mask = df[email_col].astype(str).str.contains(pattern, case=False, na=False, regex=True)
            df = df[~mask].copy()
        
        cleaned_rows = len(df)
        removed_rows = original_rows - cleaned_rows
        
        logger.info(f"  Cleaned rows: {cleaned_rows}")
        logger.info(f"  Removed rows: {removed_rows}")
        
        # Save cleaned file
        df.to_excel(self.cleaned_file, index=False, engine='openpyxl')
        logger.info(f"  Saved: {self.cleaned_file}")
        
        self.results['step1'] = {
            'original_rows': original_rows,
            'cleaned_rows': cleaned_rows,
            'removed_rows': removed_rows
        }
        
        return df
    
    def step2_create_journey_pivot(self, df: pd.DataFrame = None) -> pd.DataFrame:
        """
        Step 2: Create Journey pivot table
        - Group by Email Content Name
        - Sum email metrics
        """
        logger.info("Step 2: Creating Journey pivot table...")
        
        if df is None:
            df = pd.read_excel(self.cleaned_file)
        
        # Find columns
        column_mappings = {
            'email_content_name': ['Email Content Name', 'email content name'],
            'sends': ['Email Sends', 'email sends'],
            'deliveries': ['Email Deliveries', 'email deliveries'],
            'opens': ['Email Unique Opens', 'email unique opens', 'email unique open'],
            'clicks': ['Email Unique Clicks', 'email unique clicks', 'email unique click'],
            'unsubscribes': ['Email Unique Unsubscribes', 'email unique unsubscribes', 'email unique subscribers']
        }
        
        cols = self._get_columns(df, column_mappings)
        
        if 'email_content_name' not in cols:
            raise ValueError(f"Email Content Name column not found. Available: {list(df.columns)}")
        
        # Get value columns that exist
        value_cols = [cols[key] for key in ['sends', 'deliveries', 'opens', 'clicks', 'unsubscribes'] if key in cols]
        
        if not value_cols:
            raise ValueError(f"No metric columns found. Available: {list(df.columns)}")
        
        logger.info(f"  Aggregating columns: {value_cols}")
        
        # Create pivot (optimized groupby)
        pivot = df.groupby(cols['email_content_name'], as_index=False)[value_cols].sum()
        
        logger.info(f"  Pivot rows: {len(pivot)}")
        
        # Save
        pivot.to_excel(self.journey_pivot_file, index=False, engine='openpyxl')
        logger.info(f"  Saved: {self.journey_pivot_file}")
        
        self.results['step2'] = {
            'pivot_rows': len(pivot),
            'aggregated_columns': value_cols
        }
        
        return pivot
    
    def step3_create_rds_pivot(self) -> pd.DataFrame:
        """
        Step 3: Create RDS pivot table
        - Filter campaigns starting with 'ej'
        - Group by campaign
        - Sum sales and quantity
        """
        logger.info("Step 3: Creating RDS pivot table...")
        
        # Load RDS file (handle both CSV and Excel)
        if self.rds_file.suffix.lower() == '.csv':
            df = pd.read_csv(self.rds_file)
        else:
            df = pd.read_excel(self.rds_file)
        
        original_rows = len(df)
        logger.info(f"  Original rows: {original_rows}")
        logger.info(f"  Columns: {list(df.columns)}")
        
        # Find columns
        column_mappings = {
            'campaign': ['campaign', 'Campaign'],
            'sales': ['sales', 'Sales'],
            'quantity': ['quantity', 'Quantity']
        }
        
        cols = self._get_columns(df, column_mappings)
        
        if 'campaign' not in cols:
            raise ValueError(f"Campaign column not found. Available: {list(df.columns)}")
        
        # Filter campaigns starting with 'ej' (optimized)
        df = df[df[cols['campaign']].astype(str).str.lower().str.startswith('ej')].copy()
        
        filtered_rows = len(df)
        logger.info(f"  Filtered rows (campaign starts with 'ej'): {filtered_rows}")
        
        # Get value columns
        value_cols = [cols[key] for key in ['sales', 'quantity'] if key in cols]
        
        if not value_cols:
            raise ValueError(f"Sales/Quantity columns not found. Available: {list(df.columns)}")
        
        # Create pivot
        pivot = df.groupby(cols['campaign'], as_index=False)[value_cols].sum()
        
        logger.info(f"  Pivot rows: {len(pivot)}")
        
        # Save
        pivot.to_excel(self.rds_pivot_file, index=False, engine='openpyxl')
        logger.info(f"  Saved: {self.rds_pivot_file}")
        
        self.results['step3'] = {
            'original_rows': original_rows,
            'filtered_rows': filtered_rows,
            'pivot_rows': len(pivot)
        }
        
        return pivot
    
    def step4_merge_files(self, journey_pivot: pd.DataFrame = None, rds_pivot: pd.DataFrame = None) -> pd.DataFrame:
        """
        Step 4: Merge Journey and RDS pivots
        - Match campaign codes using exact word matching
        - Add sales and quantity to Journey data
        """
        logger.info("Step 4: Merging files...")
        
        if journey_pivot is None:
            journey_pivot = pd.read_excel(self.journey_pivot_file)
        
        if rds_pivot is None:
            rds_pivot = pd.read_excel(self.rds_pivot_file)
        
        logger.info(f"  Journey pivot rows: {len(journey_pivot)}")
        logger.info(f"  RDS pivot rows: {len(rds_pivot)}")
        
        # Find column names
        journey_cols = self._get_columns(journey_pivot, {
            'email_content_name': ['Email Content Name', 'email content name']
        })
        
        rds_cols = self._get_columns(rds_pivot, {
            'campaign': ['campaign', 'Campaign'],
            'sales': ['sales', 'Sales'],
            'quantity': ['quantity', 'Quantity']
        })
        
        # Initialize columns
        journey_pivot['sales'] = 0.0
        journey_pivot['quantity'] = 0.0
        
        # Create optimized lookup dictionary
        rds_dict = {}
        for _, row in rds_pivot.iterrows():
            campaign = str(row[rds_cols['campaign']])
            rds_dict[campaign] = {
                'sales': row.get(rds_cols.get('sales', 'sales'), 0),
                'quantity': row.get(rds_cols.get('quantity', 'quantity'), 0)
            }
        
        # Compile regex patterns once (optimization)
        campaign_patterns = {
            campaign: re.compile(r'(?:^|[^a-zA-Z0-9])' + re.escape(campaign) + r'(?:[^a-zA-Z0-9]|$)')
            for campaign in rds_dict.keys()
        }
        
        # Match campaigns
        matches_found = 0
        matched_samples = []
        
        for idx, row in journey_pivot.iterrows():
            email_content_name = str(row[journey_cols['email_content_name']])
            
            # Try to find match (optimized with pre-compiled patterns)
            for campaign, pattern in campaign_patterns.items():
                if pattern.search(email_content_name):
                    journey_pivot.at[idx, 'sales'] = rds_dict[campaign]['sales']
                    journey_pivot.at[idx, 'quantity'] = rds_dict[campaign]['quantity']
                    matches_found += 1
                    
                    if len(matched_samples) < 5:
                        matched_samples.append({
                            'campaign': campaign,
                            'email_name': email_content_name[:60]
                        })
                    break
        
        logger.info(f"  Matches found: {matches_found} out of {len(journey_pivot)}")

        # Ensure sales and quantity are proper numeric types (fix Excel display issue)
        journey_pivot['sales'] = pd.to_numeric(journey_pivot['sales'], errors='coerce').fillna(0.0)
        journey_pivot['quantity'] = pd.to_numeric(journey_pivot['quantity'], errors='coerce').fillna(0.0)

        # Save final merged file as CSV
        journey_pivot.to_csv(self.final_file, index=False)
        logger.info(f"  Saved: {self.final_file}")

        # Also save as Excel with proper number formatting (fixes Excel sum issue)
        excel_file = str(self.final_file).replace('.csv', '.xlsx')
        with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
            journey_pivot.to_excel(writer, index=False, sheet_name='Report')

            # Format sales and quantity columns as numbers
            worksheet = writer.sheets['Report']
            from openpyxl.styles import numbers, Font, PatternFill, Alignment

            # Get column indices for numeric columns
            numeric_columns = {}
            for col_name in journey_pivot.columns:
                if journey_pivot[col_name].dtype in ['int64', 'float64']:
                    numeric_columns[col_name] = journey_pivot.columns.get_loc(col_name) + 1

            sales_col_idx = journey_pivot.columns.get_loc('sales') + 1
            quantity_col_idx = journey_pivot.columns.get_loc('quantity') + 1

            # Format data rows
            for row in range(2, len(journey_pivot) + 2):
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
            total_row = len(journey_pivot) + 2

            # Add "GRAND TOTAL" label in first column
            total_label_cell = worksheet.cell(row=total_row, column=1)
            total_label_cell.value = "GRAND TOTAL"
            total_label_cell.font = Font(bold=True, size=12)
            total_label_cell.fill = PatternFill(start_color="FFD966", end_color="FFD966", fill_type="solid")
            total_label_cell.alignment = Alignment(horizontal='center', vertical='center')

            # Calculate and add totals for each numeric column
            for col_name, col_idx in numeric_columns.items():
                total_cell = worksheet.cell(row=total_row, column=col_idx)
                total_value = journey_pivot[col_name].sum()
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
            for col_idx in range(1, len(journey_pivot.columns) + 1):
                if col_idx not in numeric_columns.values():
                    cell = worksheet.cell(row=total_row, column=col_idx)
                    cell.fill = PatternFill(start_color="FFD966", end_color="FFD966", fill_type="solid")
                    cell.font = Font(bold=True)

        logger.info(f"  Saved Excel: {excel_file}")
        
        # Calculate statistics
        total_sales = journey_pivot['sales'].sum()
        total_quantity = journey_pivot['quantity'].sum()
        
        self.results['step4'] = {
            'total_rows': len(journey_pivot),
            'matched_rows': matches_found,
            'unmatched_rows': len(journey_pivot) - matches_found,
            'match_rate': f"{(matches_found / len(journey_pivot) * 100):.1f}%",
            'total_sales': float(total_sales),
            'total_quantity': int(total_quantity),
            'sample_matches': matched_samples
        }
        
        return journey_pivot
    
    def process_all(self) -> Dict[str, Any]:
        """Run all processing steps"""
        logger.info("=" * 60)
        logger.info("Starting Report Processing Pipeline")
        logger.info("=" * 60)
        
        try:
            # Step 1: Clean Journey
            cleaned_df = self.step1_clean_journey()
            
            # Step 2: Journey Pivot
            journey_pivot = self.step2_create_journey_pivot(cleaned_df)
            
            # Step 3: RDS Pivot
            rds_pivot = self.step3_create_rds_pivot()
            
            # Step 4: Merge
            final_df = self.step4_merge_files(journey_pivot, rds_pivot)
            
            logger.info("=" * 60)
            logger.info("Pipeline completed successfully!")
            logger.info("=" * 60)
            
            return self.results
            
        except Exception as e:
            logger.error(f"Processing failed: {str(e)}")
            raise

