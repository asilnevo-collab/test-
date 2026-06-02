import csv
import json
import glob

def process_ek34(filename, is_health_worker):
    personnel = []
    shifts = []
    
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter='\t')
        rows = list(reader)
        
        # In EK-3-4, data seems to be between row 9 and 25
        # The columns: 
        # 0: Row Num
        # 1: Sira No
        # 2: Name
        # 3-33: Days 1 to 31
        # Some column further right has the duty. Let's search for it.
        
        for row in rows:
            if not row: continue
            try:
                row_idx = int(row[0])
            except:
                continue
            
            # Row 9 is the first personnel
            if 9 <= row_idx <= 25:
                sira = row[1].strip()
                name = row[2].strip()
                if not name:
                    continue
                
                duty = ''
                # duty is usually somewhere after day 31. Let's scan from col 34 onwards.
                for col_val in row[34:]:
                    if col_val.strip() and col_val.strip() != '0':
                        duty = col_val.strip()
                        break
                
                p_id = f"p_{is_health_worker}_{row_idx}"
                personnel.append({
                    "id": p_id,
                    "tc_kimlik": "",
                    "ad_soyad": name,
                    "unvan_gorev": duty,
                    "is_health_worker": is_health_worker
                })
                
                # days
                for day in range(1, 32):
                    col_idx = day + 2
                    if col_idx < len(row):
                        status = row[col_idx].strip()
                        if status:
                            shifts.append({
                                "personnel_id": p_id,
                                "yil": 2026,
                                "ay": 5,
                                "gun": day,
                                "durum": status
                            })
                            
    return personnel, shifts

def find_file(pattern):
    matches = glob.glob(pattern)
    if matches:
        return matches[0]
    return None

ek3_file = find_file("EK-3-4.tsv")
ek4_file = find_file("PERSONEL*.tsv")

print("EK-3-4 File:", ek3_file)
print("PERSONEL File:", ek4_file)

all_p = []
all_s = []

if ek3_file:
    p, s = process_ek34(ek3_file, False)
    all_p.extend(p)
    all_s.extend(s)

if ek4_file:
    # We will assume PERSONEL list has similar layout. Let's just print its first 20 rows to check.
    print("\n--- PERSONEL FILE PREVIEW ---")
    with open(ek4_file, 'r', encoding='utf-8') as f:
        reader = csv.reader(f, delimiter='\t')
        for i, r in enumerate(reader):
            if i > 25: break
            print(f"Row {r[0]}: {r[1:40]}")

with open("src/server-data/extracted_personnel.json", "w", encoding='utf-8') as f:
    json.dump({"personnel": all_p, "shifts": all_s}, f, ensure_ascii=False, indent=2)

print("Saved preliminary JSON to extracted_personnel.json")
