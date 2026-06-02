import openpyxl

wb = openpyxl.load_workbook('muko.xlsm', data_only=True)

def print_sample(sheet_name, max_row=30, max_col=60):
    if sheet_name in wb.sheetnames:
        print(f"\n--- {sheet_name} ---")
        ws = wb[sheet_name]
        for r in range(1, max_row + 1):
            row_vals = []
            for c in range(1, max_col + 1):
                val = ws.cell(row=r, column=c).value
                row_vals.append(str(val).replace('\n', ' ') if val is not None else "")
            if any(row_vals):
                print(f"Row {r}: {row_vals}")

print_sample('ENG. LİSTE YAZDIR TÜM', max_row=12, max_col=60)
