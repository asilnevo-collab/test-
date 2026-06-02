import zipfile
import xml.etree.ElementTree as ET
import re
import json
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

def get_rows_data(z, file_num, shared_strings, max_rows=600):
    sheet_file = f'xl/worksheets/sheet{file_num}.xml'
    if sheet_file not in z.namelist():
        return {}
    xml_data = z.read(sheet_file)
    root = ET.fromstring(xml_data)
    cells = defaultdict(dict)
    rows = root.findall(f'.//{NS}row')
    for row in rows[:max_rows]:
        for cell in row.findall(f'{NS}c'):
            cell_ref = cell.get('r')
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
                m = re.match(r'([A-Z]+)(\d+)', cell_ref)
                if m:
                    col, row_num = m.group(1), int(m.group(2))
                    cells[row_num][col] = val
    return cells

def excel_date_to_str(serial):
    """Convert Excel date serial to YYYY-MM-DD string"""
    try:
        n = float(serial)
        if n < 1:
            return None
        # Excel epoch is 1899-12-30
        from datetime import datetime, timedelta
        d = datetime(1899, 12, 30) + timedelta(days=n)
        return d.strftime('%Y-%m-%d')
    except:
        return None

def col_to_day(col):
    """Map column letter(s) to day number for May 2026 puantaj.
    From the sheet headers, V=46143 (May 1), W=46144, etc.
    46143 = 2026-05-01 in Excel serial
    """
    # Excel serial 46143 = 2026-05-01
    # Columns V through AZ are days 1-31 of May
    cols_in_order = []
    # From the header row 10 in YAZDIR sheet:
    # V=46143, W=46144, X=46145, Y=46146, Z=46147, AA=46148, AB=46149, AC=46150, AD=46151, AE=46152, AF=46153, AG=46154, AH=46155, AI=46156, AJ=46157, AK=46158, AL=46159, AM=46160, AN=46161, AO=46162, AP=46163, AQ=46164, AR=46165, AS=46166, AT=46167, AU=46168, AV=46169, AW=46170, AX=46171, AY=46172, AZ=46173
    day_cols = ['V','W','X','Y','Z','AA','AB','AC','AD','AE','AF','AG','AH','AI','AJ','AK','AL','AM','AN','AO','AP','AQ','AR','AS','AT','AU','AV','AW','AX','AY','AZ']
    if col in day_cols:
        return day_cols.index(col) + 1
    return None

with zipfile.ZipFile('muko.xlsm', 'r') as z:
    shared_strings = get_shared_strings(z)
    mapping = get_sheet_id_to_file(z)
    
    print("Available sheets:", list(mapping.keys()))
    
    # =====================================================
    # 1. EXTRACT PUANTAJ DATA FROM ENG. LİSTE YAZDIR TÜM
    # =====================================================
    puantaj_patients = []
    puantaj_records = []  # {patient_tc, day, durum, year, month}
    
    for sheet_name, file_num in mapping.items():
        if 'YAZDIR' in sheet_name:
            print(f"\nExtracting from: {sheet_name}")
            cells = get_rows_data(z, file_num, shared_strings, max_rows=600)
            
            # Data rows start from row 11
            for row_num in sorted(cells.keys()):
                if row_num < 11:
                    continue
                row = cells[row_num]
                
                # Patient row must have TC (col H) and name (col I)
                tc = row.get('H', '').strip()
                name = row.get('I', '').strip()
                if not tc or not name or not tc.isdigit():
                    continue
                
                blok = row.get('M', '').strip()
                odeme_kodu = row.get('G', '1').strip()
                tip = row.get('N', 'YATILI').strip()
                kabul_serial = row.get('O', '')
                onay_serial = row.get('P', '')
                ayrilis_serial = row.get('Q', '')
                ayrilis_neden = row.get('R', '').strip()
                acil_yer = 'Evet' in row.get('S', '')
                tesvik = 'Evet' in row.get('T', '')
                dogum_serial = row.get('J', '')
                cinsiyet = row.get('K', '').strip()
                engel = row.get('L', '').strip()
                yerlesme = row.get('BA', '').strip()
                
                patient_data = {
                    'tc_kimlik': tc,
                    'ad_soyad': name,
                    'dogum_tarihi': excel_date_to_str(dogum_serial),
                    'cinsiyet': cinsiyet or None,
                    'engel_durumu': engel or None,
                    'blok': blok or None,
                    'yerlesim_tipi': tip,
                    'odeme_durumu': int(odeme_kodu) if odeme_kodu.isdigit() else 1,
                    'kabul_tarihi': excel_date_to_str(kabul_serial),
                    'onay_tarihi': excel_date_to_str(onay_serial),
                    'ayrilis_tarihi': excel_date_to_str(ayrilis_serial),
                    'ayrilis_nedeni': ayrilis_neden or None,
                    'acil_yerlestirme': acil_yer,
                    'tesvik': tesvik,
                    'yerlesme_birimi': yerlesme or None,
                }
                puantaj_patients.append(patient_data)
                
                # Extract daily puantaj for May 2026
                for col, val in row.items():
                    day = col_to_day(col)
                    if day is not None and val.strip():
                        puantaj_records.append({
                            'tc_kimlik': tc,
                            'yil': 2026,
                            'ay': 5,
                            'gun': day,
                            'durum': val.strip(),
                        })
    
    print(f"\nExtracted {len(puantaj_patients)} patients")
    print(f"Extracted {len(puantaj_records)} puantaj records")
    
    with open('src/server-data/extracted_patients.json', 'w', encoding='utf-8') as f:
        json.dump(puantaj_patients, f, ensure_ascii=False, indent=2)
    with open('src/server-data/extracted_puantaj.json', 'w', encoding='utf-8') as f:
        json.dump(puantaj_records, f, ensure_ascii=False, indent=2)
    print("Saved extracted_patients.json and extracted_puantaj.json")
    
    # =====================================================
    # 2. EXTRACT PERSONEL LİSTE
    # =====================================================
    for sheet_name, file_num in mapping.items():
        if 'PERSONEL' in sheet_name:
            print(f"\nExtracting from: {sheet_name}")
            cells = get_rows_data(z, file_num, shared_strings, max_rows=200)
            
            # Print first rows to understand structure
            for row_num in sorted(cells.keys())[:30]:
                row = cells[row_num]
                line = f"Row {row_num}: "
                for col in sorted(row.keys()):
                    val = row[col].replace('\n', '|')
                    line += f"{col}={repr(val)} "
                print(line)
    
    # =====================================================
    # 3. EXTRACT EK-3-4
    # =====================================================
    for sheet_name, file_num in mapping.items():
        if 'EK-3-4' in sheet_name:
            print(f"\nExtracting from: {sheet_name}")
            cells = get_rows_data(z, file_num, shared_strings, max_rows=100)
            
            for row_num in sorted(cells.keys())[:50]:
                row = cells[row_num]
                line = f"Row {row_num}: "
                for col in sorted(row.keys()):
                    val = row[col].replace('\n', '|')
                    line += f"{col}={repr(val)} "
                print(line)
