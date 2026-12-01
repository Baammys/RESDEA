import zipfile, xml.etree.ElementTree as ET

dst = r"C:\Users\Gbagada YFC\.gemini\antigravity\scratch\DIRA_SUB\repaired_RADET_analyzer.xlsx"
with zipfile.ZipFile(dst, 'r') as zf:
    for s in ['xl/worksheets/sheet1.xml', 'xl/worksheets/sheet2.xml']:
        xml_data = zf.read(s)[:5000].decode('utf-8', 'ignore')
        print(f"\n=== {s} snippet ===")
        print(xml_data[:1000])
