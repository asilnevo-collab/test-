import zipfile
import xml.etree.ElementTree as ET

with zipfile.ZipFile('muko.xlsm', 'r') as z:
    wb_xml = z.read('xl/workbook.xml')
    root = ET.fromstring(wb_xml)
    ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    sheets = root.findall('.//ns:sheet', ns)
    print("Excel Sayfaları (Sheet Sekmeleri):")
    for i, s in enumerate(sheets, 1):
        name = s.get('name')
        print(f"  {i:2}. {name}")
