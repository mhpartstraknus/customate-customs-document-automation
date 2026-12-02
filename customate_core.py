import base64, io, re
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image


# Conservative defaults based on the part name. Keep functions broad when the name
# does not make a specific use clear.
MATERIAL_RULES = [
    (["WIRING HARNESS", "HARNESS", "CABLE ASSY", "CABLE", "SENSOR", "SWITCH",
      "KEYBOARD", "DISPLAY", "CONTACTOR", "CIRCUIT CARD", "CONNECTOR",
      "BUTTON"], "engineering plastic"),
    (["WHEEL POLYURETHANE", "WHEEL VULKOLLAN", "POLYURETHANE", "VULKOLLAN"],
     "polymer berkekuatan tinggi"),
    (["RUBBER", "CUSHION", "BUMPER", "HOSE", "SEAL", "O-RING", "RING O",
      "U-PACKING", "PACKING"], "rubber dan synthetic polymer"),
    (["GASKET"], "gasket sheet berbasis compressed fiber"),
    (["BRUSH"], "carbon"),
    (["FAN"], "engineering plastic"),
    (["BEARING", "SHAFT", "AXLE", "GEAR", "VALVE", "PIPE", "LEVER",
      "BRACKET", "PLATE", "COVER", "PUMP", "CYLINDER", "YOKE"],
     "metal alloy"),
]

# Only use functions that can be reasonably read from a common part name.
FUNCTION_RULES = [
    (["BEARING"], "menopang komponen yang bergerak"),
    (["SHAFT"], "meneruskan gerakan antar komponen"),
    (["AXLE"], "menopang roda atau komponen yang terpasang"),
    (["GEAR"], "meneruskan gerakan melalui roda gigi"),
    (["VALVE"], "mengatur aliran"),
    (["PIPE"], "menyalurkan fluida atau gas"),
    (["HOSE"], "menyalurkan fluida atau udara"),
    (["SEAL", "O-RING", "RING O", "U-PACKING", "PACKING"],
     "membantu merapatkan sambungan"),
    (["GASKET"], "membantu merapatkan sambungan"),
    (["BRACKET"], "menopang atau memasang komponen"),
    (["PLATE"], "menjadi bagian pelat pada suatu komponen"),
    (["COVER"], "menutup bagian komponen"),
    (["LEVER"], "membantu menggerakkan komponen"),
    (["PUMP"], "memindahkan fluida"),
    (["CYLINDER"], "menjadi bagian berbentuk silinder"),
    (["YOKE"], "menghubungkan atau menopang bagian komponen"),
    (["WHEEL"], "menjadi bagian roda"),
    (["FAN"], "menggerakkan udara"),
    (["SENSOR"], "mendeteksi kondisi tertentu"),
    (["SWITCH"], "menghubungkan atau memutus aliran"),
    (["HARNESS", "CABLE", "CONNECTOR"], "menghubungkan bagian atau komponen"),
    (["DISPLAY"], "menampilkan informasi"),
    (["KEYBOARD"], "menerima masukan melalui tombol"),
    (["BRUSH"], "menjadi bagian sikat atau kontak"),
]

def draft(name, index=0):
    clean_name = " ".join(str(name).strip().split())
    upper_name = clean_name.upper()

    material = next(
        (value for keywords, value in MATERIAL_RULES
         if any(keyword in upper_name for keyword in keywords)),
        "belum dapat dipastikan"
    )
    function = next(
        (value for keywords, value in FUNCTION_RULES
         if any(keyword in upper_name for keyword in keywords)),
        "menjadi bagian dari suatu komponen"
    )

    # Keep the wording straightforward and varied, without adding claims about
    # performance, durability, or systems that are not stated in the part name.
    if material == "belum dapat dipastikan":
        templates = [
            f"Material {clean_name} ini belum dapat dipastikan dari namanya. Part ini digunakan untuk {function}.",
            f"Dari nama part, material {clean_name} ini belum dapat dipastikan. Fungsinya untuk {function}.",
        ]
    else:
        templates = [
            f"Terbuat dari material {material}. {clean_name} ini digunakan untuk {function} selama operasional.",
            f"{clean_name} ini berbahan {material} dan berfungsi untuk {function}.",
            f"Material {material} digunakan pada {clean_name} ini. Fungsinya untuk {function}.",
            f"{clean_name} ini menggunakan material {material} untuk {function}.",
            f"Berbahan {material}, {clean_name} ini membantu {function}.",
        ]
    return material, templates[index % len(templates)]

def add_formatted_function(paragraph,text,part_name,formatting):
 terms=['metal alloy','engineering plastic','rubber','synthetic polymer','gasket sheet','compressed fiber','carbon','glass','hose','o-ring','seal','bearing','shaft','gear','valve','pipe','lever','brake shoe','cylinder','pump','switch','sensor','keyboard','display','harness','cable','button','roller','belt','radiator','horn','motor','coil','ring','gasket','packing','coolant','intake','overhaul','fan','mast','king pin']
 terms.append(part_name.strip())
 pattern=re.compile(r'(?<![A-Za-z])(?:'+'|'.join(re.escape(t) for t in sorted(set(terms),key=len,reverse=True) if t)+r')(?![A-Za-z])',re.I)
 cursor=0
 def add(value,italic):
  if not value:return
  run=paragraph.add_run(value)
  if formatting is not None:run._r.insert(0,deepcopy(formatting))
  run.bold=False;run.italic=italic
 for match in pattern.finditer(text):
  add(text[cursor:match.start()],False);add(match.group(),True);cursor=match.end()
 add(text[cursor:],False)

def parse_doc(data):
 d=Document(io.BytesIO(data)); parts=[]
 for ti,t in enumerate(d.tables):
  header=None
  for ri,row in enumerate(t.rows):
   vals=[c.text.strip() for c in row.cells]
   upper=[v.upper() for v in vals]
   if 'PART NUMBER' in upper and 'FUNCTION' in upper:
    header={key:upper.index(key) for key in ['PART NUMBER','DESCRIPTION','FUNCTION']};continue
   if header is None or len({id(c._tc) for c in row.cells})<3: continue
   pn=vals[header['PART NUMBER']]; name=vals[header['DESCRIPTION']]
   if not pn or pn=='Detail Picture':continue
   image=''; picrow=None
   if ri+1<len(t.rows) and 'Detail Picture' in t.rows[ri+1].cells[0].text:
    picrow=ri+1
    blips=t.rows[picrow]._tr.xpath('.//a:blip')
    if blips:
     rid=blips[0].get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
     img=d.part.related_parts[rid]
     image='data:'+img.content_type+';base64,'+base64.b64encode(img.blob).decode()
   mat,txt=draft(name,len(parts))
   parts.append(dict(id=len(parts),pn=pn,name=name,function=vals[header['FUNCTION']] or txt,material=mat,image=image,reviewed=False,table=ti,row=ri,col=header['FUNCTION'],picrow=picrow,source=''))
 if not parts:raise ValueError('A table containing Part Number, Description, and Function was not found.')
 return d,parts

def jakarta_document_date():
 now=datetime.now(timezone(timedelta(hours=7)))
 months=['Januari','Februari','Maret','April','Mei','Juni','Juli','Agustus','September','Oktober','November','Desember']
 return f'Jakarta, {now.day} {months[now.month-1]} {now.year}'

def update_letter_layout(doc):
 # Keep section margins supplied by the template. Align the signature inside them.
 body=next((p for p in doc.paragraphs if p.text.strip().lower()=='dengan hormat,'),None)
 signature=next((i for i,p in enumerate(doc.paragraphs) if p.text.strip().lower()=='hormat kami'),None)
 if signature is not None:
  section=doc.sections[0];usable=section.page_width-section.left_margin-section.right_margin
  block_width=min(usable,Cm(8.5))
  for p in doc.paragraphs[signature:]:
   text=p.text.strip()
   if text.startswith('DETAIL GAMBAR'):break
   if not text:continue
   if not (text.lower()=='hormat kami' or text.startswith('(') or 'dept' in text.lower() or 'department' in text.lower()):continue
   if body is not None:p.style=body.style
   p.paragraph_format.left_indent=Cm(0)
   p.paragraph_format.right_indent=Cm(0)
   p.paragraph_format.first_line_indent=Cm(0)
   p.alignment=WD_ALIGN_PARAGRAPH.LEFT
   p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(3)
   p.paragraph_format.line_spacing=1
   for run in p.runs:
    run.font.size=Pt(11)
    if body is not None and body.runs:
     if body.runs[0].font.name:run.font.name=body.runs[0].font.name
   # Strip leading spaces without replacing run formatting.
   for run in p.runs:
    if run.text.strip():run.text=run.text.lstrip();break
    run.text=''
 for p in doc.paragraphs:
  if re.match(r'^\s*Jakarta\s*,\s*\d',p.text,re.I):
   fmt=next((deepcopy(r._r.rPr) for r in p.runs if r._r.rPr is not None),None)
   for run in list(p.runs):p._p.remove(run._r)
   r=p.add_run(jakarta_document_date())
   if fmt is not None:r._r.insert(0,fmt)
   r.font.size=Pt(11)
   break

def export_doc(d,parts,changes):
 if len(changes)!=len(parts):raise ValueError('The item list is incomplete.')
 for original,change in zip(parts,changes):
  if change.get('id')!=original['id']:raise ValueError('The item order has changed.')
  if not change.get('function','').strip():raise ValueError('Function is empty for '+original['pn'])
 # Clone to preserve the uploaded document across retries.
 buf=io.BytesIO();d.save(buf); out=Document(io.BytesIO(buf.getvalue()))
 update_letter_layout(out)
 for original,c in zip(parts,changes):
  table=out.tables[original['table']]; cell=table.rows[original['row']].cells[original['col']]
  p=cell.paragraphs[0]; fmt=None
  for existing_run in p.runs:
   if existing_run._r.rPr is not None:
    fmt=deepcopy(existing_run._r.rPr);break
  if fmt is None:
   desc=table.rows[original['row']].cells[2]
   for paragraph in desc.paragraphs:
    if paragraph.runs and paragraph.runs[0]._r.rPr is not None:
     fmt=deepcopy(paragraph.runs[0]._r.rPr);break
  for child in list(p._p):
   if child.tag.endswith('}r'):p._p.remove(child)
  add_formatted_function(p,c['function'].strip(),original['name'],fmt)
  for extra in cell.paragraphs[1:]:extra._p.getparent().remove(extra._p)
  if not c.get('image'):continue
  if original['picrow'] is None:raise ValueError('Detail Picture row not found for '+original['pn'])
  pc=table.rows[original['picrow']].cells[0]
  # Retain the existing label paragraph and its original runs/styles.
  label_paragraph=next((paragraph for paragraph in pc.paragraphs if 'detail picture' in paragraph.text.lower()),None)
  if label_paragraph is None:label_paragraph=pc.paragraphs[0]
  for paragraph in list(pc.paragraphs):
   if paragraph._p is not label_paragraph._p:paragraph._p.getparent().remove(paragraph._p)
  for drawing in list(label_paragraph._p.xpath('.//w:drawing')):
   drawing.getparent().remove(drawing)
  if not label_paragraph.text.strip():
   label_paragraph.add_run('Detail Picture')
  raw=base64.b64decode(c['image'].split(',',1)[1],validate=True)
  im=Image.open(io.BytesIO(raw)); im.verify(); im=Image.open(io.BytesIO(raw)).convert('RGB');im.thumbnail((1600,1200))
  b=io.BytesIO();im.save(b,format='PNG'); b.seek(0)
  width,height=im.size; scale=min(5.4/width,2.7/height)
  picture_paragraph=pc.add_paragraph()
  picture_paragraph.alignment=WD_ALIGN_PARAGRAPH.CENTER
  picture_paragraph.add_run().add_picture(b,width=Inches(width*scale),height=Inches(height*scale))
  spacer=pc.add_paragraph()
  spacer.paragraph_format.space_before=Pt(0)
  spacer.paragraph_format.space_after=Pt(0)
  spacer.paragraph_format.line_spacing=Pt(12)
  spacer.add_run().font.size=Pt(12)
 b=io.BytesIO();out.save(b);return b.getvalue()
