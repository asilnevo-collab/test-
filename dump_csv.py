import zipfile
import xml.etree.ElementTree as ET
import csv
import sys
from collections import defaultdict

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'

def get_shared_strings(z):
    if 'xl/sharedStrings.xml' in z.namelist():
        ss_xml = z.read('xl/sharedStrings.xml')
        root = ET.fromstring(ss_xml)
        strings = []
        for si in root.findall(f'{NS}si'):
            t_elements = si.findall(f'.//{NS}t')
            text = ''.join(t.text or '' for t in t_elements)
            strings.append(text)
        return strings
    return []

def get_sheet_id_to_file(z):
    rels_xml = z.read('xl/_rels/workbook.xml.rels')
    rels_root = ET.fromstring(rels_xml)
    rid_to_file = {}
    for rel in rels_root.findall('{http://schemas.openxmlformats.org/package/2006/relationships}Relationship'):
        rid = rel.get('Id')
        target = rel.get('Target')
        if 'worksheets/sheet' in target:
            file_num = int(target.replace('worksheets/sheet', '').replace('.xml', ''))
            rid_to_file[rid] = file_num
    wb_xml = z.read('xl/workbook.xml')
    wb_root = ET.fromstring(wb_xml)
    ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    sheets = wb_root.findall('.//ns:sheet', ns)
    result = {}
    for s in sheets:
        name = s.get('name')
        rid = s.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
        if rid in rid_to_file:
            result[name] = rid_to_file[rid]
    return result

def dump_sheet_to_csv(z, sheet_name, file_num, shared_strings, max_rows=100):
    sheet_file = f'xl/worksheets/sheet{file_num}.xml'
    xml_data = z.read(sheet_file)
    root = ET.fromstring(xml_data)
    
    with open(f"{sheet_name.replace('/', '_')}.tsv", 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f, delimiter='\t')
        
        # Get all cell refs to find max col
        cols = set()
        rows_data = defaultdict(dict)
        for row in root.findall(f'.//{NS}row')[:max_rows]:
            row_num = int(row.get('r'))
            for cell in row.findall(f'{NS}c'):
                cell_ref = cell.get('r')
                col_letter = ''.join([c for c in cell_ref if c.isalpha()])
                cols.add(col_letter)
                cell_type = cell.get('t', '')
                v_el = cell.find(f'{NS}v')
                val = ''
                if v_el is not None and v_el.text is not None:
                    if cell_type == 's':
                        idx = int(v_el.text)
                        val = shared_strings[idx] if idx < len(shared_strings) else ''
                    else:
                        val = v_el.text
                if val:
                    rows_data[row_num][col_letter] = val.replace('\n', ' ')
        
        if not cols:
            return
            
        def col_key(c):
            return len(c), c
        sorted_cols = sorted(list(cols), key=col_key)
        
        writer.writerow(['Row'] + sorted_cols)
        for row_num in sorted(rows_data.keys()):
            row_vals = [str(row_num)] + [rows_data[row_num].get(c, '') for c in sorted_cols]
            writer.writerow(row_vals)

with zipfile.ZipFile('muko.xlsm', 'r') as z:
    shared_strings = get_shared_strings(z)
    mapping = get_sheet_id_to_file(z)
    
    for sheet_name, file_num in mapping.items():
        if 'PERSONEL' in sheet_name or 'EK-3' in sheet_name or 'EK-4' in sheet_name:
            dump_sheet_to_csv(z, sheet_name, file_num, shared_strings, max_rows=50)
            print(f"Dumped {sheet_name}")
