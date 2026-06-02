import openpyxl
import json
import uuid
import datetime

wb = openpyxl.load_workbook('muko.xlsm', data_only=True)

def format_date(val):
    if isinstance(val, datetime.datetime):
        return val.strftime('%Y-%m-%d')
    return None

# -----------------------------------------
# 1. PERSONNEL & SHIFTS
# -----------------------------------------
personnel_list = []
if 'PERSONEL LİSTE' in wb.sheetnames:
    ws = wb['PERSONEL LİSTE']
    for r in range(5, 200):
        tc = str(ws.cell(row=r, column=5).value or '').strip()
        name = str(ws.cell(row=r, column=6).value or '').strip()
        gorev = str(ws.cell(row=r, column=8).value or '').strip()
        
        ise_baslama = format_date(ws.cell(row=r, column=9).value)
        isten_ayrilma = format_date(ws.cell(row=r, column=10).value)
        ayrilma_nedeni = str(ws.cell(row=r, column=11).value or '').strip()
        calisma_suresi = str(ws.cell(row=r, column=12).value or '').strip()
        
        if name and name != 'None':
            personnel_list.append({
                'id': str(uuid.uuid4()),
                'tc_kimlik': tc.replace('.0', '') if tc != 'None' else '',
                'ad_soyad': name,
                'unvan_gorev': gorev if gorev != 'None' else '',
                'is_health_worker': 'SAĞ' in gorev.upper() or 'HEMŞ' in gorev.upper() or 'SAĞ. PERS.' in gorev.upper(),
                'ise_baslama': ise_baslama,
                'isten_ayrilma': isten_ayrilma,
                'ayrilma_nedeni': ayrilma_nedeni if ayrilma_nedeni != 'None' else '',
                'calisma_suresi': calisma_suresi if calisma_suresi != 'None' else ''
            })

personnel_by_name = {p['ad_soyad'].upper(): p for p in personnel_list}

shifts_list = []
if 'EK-3-4' in wb.sheetnames:
    ws = wb['EK-3-4']
    for r in range(10, 150):
        name = str(ws.cell(row=r, column=3).value or '').strip()
        if not name or name == 'None':
            continue
            
        p = personnel_by_name.get(name.upper())
        if not p:
            new_p = {
                'id': str(uuid.uuid4()),
                'tc_kimlik': '',
                'ad_soyad': name,
                'unvan_gorev': '',
                'is_health_worker': False,
                'ise_baslama': None,
                'isten_ayrilma': None,
                'ayrilma_nedeni': '',
                'calisma_suresi': ''
            }
            personnel_list.append(new_p)
            personnel_by_name[name.upper()] = new_p
            p = new_p
            
        for d in range(1, 32):
            val = str(ws.cell(row=r, column=3+d).value or '').strip()
            if val and val != 'None':
                shifts_list.append({
                    'personnel_id': p['id'],
                    'yil': 2026,
                    'ay': 5,
                    'gun': d,
                    'durum': val
                })

with open('src/server-data/personnel-db.json', 'w', encoding='utf-8') as f:
    json.dump({'personnel': personnel_list, 'shifts': shifts_list}, f, ensure_ascii=False, indent=2)

print(f"Extracted {len(personnel_list)} personnel and {len(shifts_list)} shifts.")

# -----------------------------------------
# 2. PATIENTS & PUANTAJ
# -----------------------------------------
patients_list = []
puantaj_db = {} 

if 'ENG. LİSTE YAZDIR TÜM' in wb.sheetnames:
    ws = wb['ENG. LİSTE YAZDIR TÜM']
    for r in range(11, 400):
        tc = str(ws.cell(row=r, column=8).value or '').strip()
        name = str(ws.cell(row=r, column=9).value or '').strip()
        
        if not tc or tc == 'None' or not tc.isdigit():
            continue
            
        patient_id = str(uuid.uuid4())
        
        blok = str(ws.cell(row=r, column=13).value or '').strip()
        odeme = str(ws.cell(row=r, column=7).value or '1').strip()
        tip = str(ws.cell(row=r, column=14).value or 'YATILI').strip()
        acil = 'Evet' in str(ws.cell(row=r, column=19).value or '')
        tesvik = 'Evet' in str(ws.cell(row=r, column=20).value or '')
        
        patients_list.append({
            'id': patient_id,
            'sira_no': None,
            'tc_kimlik': tc,
            'ad_soyad': name,
            'dogum_tarihi': format_date(ws.cell(row=r, column=10).value),
            'cinsiyet': str(ws.cell(row=r, column=11).value or '') or None,
            'engel_durumu': str(ws.cell(row=r, column=12).value or '') or None,
            'blok': blok if blok != 'None' else '',
            'yerlesim_tipi': tip if tip != 'None' else '',
            'odeme_durumu': int(float(odeme)) if odeme.replace('.','').isdigit() else 1,
            'kabul_tarihi': format_date(ws.cell(row=r, column=15).value),
            'onay_tarihi': format_date(ws.cell(row=r, column=16).value),
            'ayrilis_tarihi': format_date(ws.cell(row=r, column=17).value),
            'ayrilis_nedeni': str(ws.cell(row=r, column=18).value or '') or None,
            'acil_yerlestirme': acil,
            'tesvik': tesvik,
            'egitim_durumu': None,
            'yerlesme_birimi': str(ws.cell(row=r, column=53).value or '') or None
        })
        
        puantaj_key = f"2026-05_{patient_id}"
        days_dict = {}
        for d in range(1, 32):
            val = str(ws.cell(row=r, column=21+d).value or '').strip()
            if val and val != 'None':
                days_dict[str(d)] = val
        if days_dict:
            puantaj_db[puantaj_key] = days_dict

with open('src/server-data/patients-db.json', 'w', encoding='utf-8') as f:
    json.dump(patients_list, f, ensure_ascii=False, indent=2)

with open('src/server-data/puantaj-db.json', 'w', encoding='utf-8') as f:
    json.dump(puantaj_db, f, ensure_ascii=False, indent=2)

print(f"Extracted {len(patients_list)} patients and their puantaj.")
