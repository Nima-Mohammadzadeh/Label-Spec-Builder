"""Build the fillable Printing & Encoding Proof template (templates/Proof_Template.pdf).

Layout follows the team's Word proof (Proof V3.docx): label photo and encoding /
scanning photos on the left, proof details on the right, customer approval at
the bottom. Proof Library V2.22.1+ reads the form fields directly (see
docs/PROOF_TEMPLATE.md), so the PDF does not need to be flattened.

Dev tool only (needs reportlab and pypdf): python3 tools/build_proof_template.py [out.pdf]
"""
import io, sys
from pathlib import Path
from reportlab.lib.colors import Color, HexColor, black, white
from reportlab.pdfgen import canvas
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (ArrayObject, BooleanObject, DecodedStreamObject, DictionaryObject, FloatObject,
                           NameObject, NumberObject, TextStringObject)

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'templates' / 'Proof_Template.pdf'
W, H = 792, 612            # US Letter landscape, like the Word proof
FILL = Color(0.90, 0.95, 1.0)
GRAY = HexColor('#555555')
RED = HexColor('#d00000')
MID = 396                  # column divider

# (field name read by Proof Library, label printed on the proof, tooltip)
DETAILS = [
    ('Customer', 'Customer:', 'Customer name as used in Proof Library'),
    ('Part Description', 'Part Description:', 'Short item description'),
    ('UPC or Item Number', 'Item Number / UPC:', 'UPC (8-14 digits) or the item / part number'),
    ('Label Size', 'Label Size:', 'Actual printed label size, e.g. 4 x 6 in'),
    ('PO', 'PO:', ''),
    ('Inlay', 'Inlay:', ''),
    ('Barcode Type', 'Barcode Type:', ''),
    ('Encoding Scheme', 'Encoding Scheme:', ''),
    ('Font Type and Size', 'Font Type and Size:', ''),
    ('Human Readable', 'Human Readable:', ''),
    ('Print', 'Print:', ''),
    ('Printer Speed', 'Printer Speed:', ''),
    ('Printer Darkness', 'Printer Darkness:', ''),
    ('Starting Serial', 'Starting Serial:', ''),
    ('Rewind Orientation', 'Rewind Orientation:', ''),
]
PHOTOS = [  # (name, caption, x0, y0, x1, y1)
    ('Label Photo', 'Click to add photo of the actual printed label', 48, 330, 384, 538),
    ('Scan Photo 1', 'Click to add encoding / scanning photo', 48, 44, 212, 282),
    ('Scan Photo 2', 'Click to add encoding / scanning photo', 220, 44, 384, 282),
]


def page():
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(W, H))
    c.setTitle('Printing & Encoding Proof'); c.setAuthor('Proof Library template'); c.setSubject('Proof template V1')
    form = c.acroForm

    def field(name, x, y, w, tip='', size=10, h=15):
        form.textfield(name=name, tooltip=tip or name, x=x, y=y, width=w, height=h, fontName='Helvetica',
                       fontSize=size, borderWidth=0, fillColor=FILL, textColor=black, forceBorder=False)

    # Frame: double border and column divider, as in the Word proof.
    c.setLineWidth(1.5); c.rect(30, 30, W - 60, H - 60); c.setLineWidth(0.75); c.rect(34, 34, W - 68, H - 68)
    c.line(MID, 34, MID, H - 34); c.line(34, 312, MID, 312)

    # Left column: photos.
    c.setFont('Helvetica-Bold', 14)
    c.drawCentredString((34 + MID) / 2, 552, 'ACTUAL PRINTED LABEL')
    c.drawCentredString((34 + MID) / 2, 292, 'ENCODING & SCANNING CONFIRMATION')

    # Right column: proof details.
    x0, x1 = MID + 14, W - 46
    c.setFont('Helvetica-Bold', 16)
    title = 'PRINTING & ENCODING PROOF'; tw = c.stringWidth(title, 'Helvetica-Bold', 16); tx = (x0 + x1 - tw) / 2
    c.drawString(tx, 552, title); c.setLineWidth(1); c.line(tx, 549, tx + tw, 549)
    c.setFont('Helvetica-Bold', 11); c.drawString(x0, 524, 'PROOF ID:')
    field('Proof ID', x0 + 62, 520, 150, 'Proof ID or date customers quote on reorders', size=11, h=16)
    c.setFillColor(RED); c.setFont('Helvetica', 9); c.drawString(x0, 506, 'Please reference this proof ID on reorders.'); c.setFillColor(black)

    fx = x0 + 118; y = 482
    for name, label, tip in DETAILS:
        c.setFont('Helvetica-Bold', 10); c.drawString(x0, y + 4, label)
        field(name, fx, y, x1 - fx, tip)
        y -= 19.5

    # Customer approval.
    y += 2
    c.setLineWidth(0.75); c.line(MID, y + 8, W - 34, y + 8)
    c.setFont('Helvetica-Bold', 11); c.drawString(x0, y - 8, 'CUSTOMER APPROVAL')
    c.setFont('Helvetica', 8); c.setFillColor(GRAY)
    c.drawString(x0, y - 21, 'Please check all text, barcode and encoding data before approving.'); c.setFillColor(black)
    rows = [('Approved By', 'Approved By:', 'Name of the customer contact who approved this proof'),
            ('Approval Date', 'Date Approved:', 'Date the customer approved (mm/dd/yyyy)')]
    ry = y - 42
    for name, label, tip in rows:
        c.setFont('Helvetica-Bold', 10); c.drawString(x0, ry + 4, label)
        field(name, fx, ry, 150, tip)
        ry -= 19.5
    c.setFont('Helvetica-Bold', 10); c.drawString(x0, ry + 4, 'Signature:')
    c.setLineWidth(0.5); c.line(fx, ry, x1, ry)
    sig = (fx, ry, x1, ry + 17)

    # Internal Proof Library fields (small, last on the sheet).
    iy = 42
    c.setLineWidth(0.5); c.setStrokeColor(GRAY); c.line(x0, iy + 42, x1, iy + 42); c.setStrokeColor(black)
    c.setFont('Helvetica-Bold', 7.5); c.setFillColor(GRAY)
    c.drawString(x0, iy + 32, 'FOR PROOF LIBRARY (internal)')
    c.setFont('Helvetica', 7.5)
    c.drawString(x0, iy + 19, 'Item Type'); c.drawString(x0 + 128, iy + 19, 'Replaces Proof ID')
    c.drawString(x0, iy + 3, 'Approval Email / Ticket'); c.setFillColor(black)
    form.choice(name='Item Type', tooltip='UPC or Non-UPC', value=' ', options=[' ', 'UPC', 'Non-UPC'],
                x=x0 + 40, y=iy + 16, width=80, height=13, fontName='Helvetica', fontSize=8, borderWidth=0, fillColor=FILL,
                fieldFlags='combo')
    field('Replaces Proof ID', x0 + 196, iy + 16, x1 - x0 - 196, 'Proof ID this proof updates, e.g. PF-1A2B3C4D5E6F7A8B. Blank for a new item', size=8, h=13)
    field('Approval Reference', x0 + 88, iy, x1 - x0 - 88, 'Approval email subject, ticket or document', size=8, h=13)
    c.showPage(); c.save()
    return buf.getvalue(), sig


def js(code):
    return DictionaryObject({NameObject('/S'): NameObject('/JavaScript'), NameObject('/JS'): TextStringObject(code)})


def stream(writer, content, bbox):
    s = DecodedStreamObject(); s.set_data(content.encode('latin-1'))
    s.update({NameObject('/Type'): NameObject('/XObject'), NameObject('/Subtype'): NameObject('/Form'),
              NameObject('/BBox'): ArrayObject([FloatObject(v) for v in bbox]),
              NameObject('/Resources'): DictionaryObject({NameObject('/Font'): DictionaryObject({
                  NameObject('/Helv'): DictionaryObject({NameObject('/Type'): NameObject('/Font'),
                                                         NameObject('/Subtype'): NameObject('/Type1'),
                                                         NameObject('/BaseFont'): NameObject('/Helvetica'),
                                                         NameObject('/Encoding'): NameObject('/WinAnsiEncoding')})})})})
    return writer._add_object(s)


def build():
    data, sig = page()
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(data)))
    pg = w.pages[0]; acro = w._root_object['/AcroForm']; fields = acro['/Fields']
    annots = pg['/Annots']

    # Date Approved: Acrobat date format, stored as mm/dd/yyyy (Proof Library accepts it).
    for a in annots:
        f = a.get_object()
        if f.get('/T') == 'Approval Date':
            f[NameObject('/AA')] = DictionaryObject({
                NameObject('/F'): js('AFDate_FormatEx("mm/dd/yyyy");'),
                NameObject('/K'): js('AFDate_KeystrokeEx("mm/dd/yyyy");')})

    # Photo boxes: push buttons that import a picture or PDF when clicked.
    for name, caption, x0, y0, x1, y1 in PHOTOS:
        bw, bh = x1 - x0, y1 - y0
        tw = len(caption) * 4.4
        ap = (f'0.95 0.97 1 rg 0 0 {bw} {bh} re f 0.55 G 1 w [4 3] 0 d 1 1 {bw-2} {bh-2} re S '
              f'BT /Helv 9 Tf 0.35 g {max(4, (bw - tw) / 2):.1f} {bh / 2 - 3:.1f} Td ({caption}) Tj ET')
        btn = DictionaryObject({
            NameObject('/Type'): NameObject('/Annot'), NameObject('/Subtype'): NameObject('/Widget'),
            NameObject('/FT'): NameObject('/Btn'), NameObject('/Ff'): NumberObject(65536),
            NameObject('/T'): TextStringObject(name), NameObject('/TU'): TextStringObject(caption),
            NameObject('/Rect'): ArrayObject([FloatObject(v) for v in (x0, y0, x1, y1)]),
            NameObject('/F'): NumberObject(4), NameObject('/P'): pg.indirect_reference,
            NameObject('/DA'): TextStringObject('/Helv 9 Tf 0.35 g'),
            NameObject('/MK'): DictionaryObject({
                NameObject('/CA'): TextStringObject(caption), NameObject('/TP'): NumberObject(0),
                NameObject('/BG'): ArrayObject([FloatObject(0.95), FloatObject(0.97), FloatObject(1)]),
                NameObject('/IF'): DictionaryObject({NameObject('/SW'): NameObject('/A'), NameObject('/S'): NameObject('/P'),
                                                     NameObject('/A'): ArrayObject([FloatObject(0.5), FloatObject(0.5)]),
                                                     NameObject('/FB'): BooleanObject(True)})}),
            NameObject('/AP'): DictionaryObject({NameObject('/N'): stream(w, ap, (0, 0, bw, bh))}),
            NameObject('/A'): js('if (event.target.buttonImportIcon() == 0) event.target.buttonPosition = position.iconOnly;'),
        })
        ref = w._add_object(btn); annots.append(ref); fields.append(ref)

    # Customer signature: a digital signature field (Acrobat / Reader "Sign").
    sigf = DictionaryObject({
        NameObject('/Type'): NameObject('/Annot'), NameObject('/Subtype'): NameObject('/Widget'),
        NameObject('/FT'): NameObject('/Sig'), NameObject('/T'): TextStringObject('Customer Signature'),
        NameObject('/TU'): TextStringObject('Customer signature'), NameObject('/F'): NumberObject(4),
        NameObject('/Rect'): ArrayObject([FloatObject(v) for v in sig]), NameObject('/P'): pg.indirect_reference})
    ref = w._add_object(sigf); annots.append(ref); fields.append(ref)

    w.set_need_appearances_writer(True)
    w.add_metadata({'/Title': 'Printing & Encoding Proof', '/Subject': 'Proof Library proof template V1'})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('wb') as f:
        w.write(f)
    print(OUT)


if __name__ == '__main__':
    build()
