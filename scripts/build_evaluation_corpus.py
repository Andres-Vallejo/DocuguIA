"""Regenerate fictional fixtures. Optional dev tools: reportlab, python-docx.

These figures were invented for development checks, not copied from work files.
Run from a checkout; normal use/tests do not require these extra libraries.
"""
import csv
import json
from pathlib import Path

from docx import Document
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'demo/investment'
DEST.mkdir(parents=True, exist_ok=True)
REGIONS = [('Amazonía', 9, 14), ('Orinoquía', 7, 11), ('Caribe', 12, 18),
           ('Pacífico', 8, 13), ('Andina', 16, 24), ('Insular', 4, 6)]


def csv_file(name, rows):
    with (DEST / name).open('w', encoding='utf-8', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows(rows)


styles = getSampleStyleSheet()
story = [Paragraph('EXPEDIENTE AURORA - EJEMPLO FICTICIO', styles['Title']),
         Paragraph('1. Objeto y alcance', styles['Heading1']),
         Paragraph('Renovación ficticia de conectividad del Instituto Aurora. Todas las cifras son inventadas. '
                   'El expediente distingue equipos, servicios, presupuesto, plazos y versiones. '
                   'No representa una contratación real ni una institución existente.', styles['BodyText']),
         Spacer(1, 24),
         Paragraph('1.1. Criterios de lectura', styles['Heading2']),
         Paragraph('Las cantidades regionales aparecen en la página siguiente. La fila Total equipos es explícita. '
                   'Un total nacional no permite inferir el desglose de una sede.', styles['BodyText']), PageBreak(),
         Paragraph('2. Cantidades por sede', styles['Heading1'])]
rows = [['Sede', 'Equipo', 'Cantidad', 'Unidad']]
for region, switches, aps in REGIONS:
    rows.extend([[region, 'Switches', str(switches), 'unidades'],
                 [region, 'Puntos de acceso', str(aps), 'unidades'],
                 [region, 'Total equipos', str(switches + aps), 'unidades']])
table = Table(rows, colWidths=[100, 150, 80, 100], repeatRows=1)
table.setStyle(TableStyle([('GRID', (0, 0), (-1, -1), .5, colors.grey),
                          ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e4edde')),
                          ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                          ('FONTSIZE', (0, 0), (-1, -1), 10),
                          ('TOPPADDING', (0, 0), (-1, -1), 7),
                          ('BOTTOMPADDING', (0, 0), (-1, -1), 7)]))
story.append(table)
SimpleDocTemplate(str(DEST / 'cantidades_actual.pdf'), pagesize=A4).build(story)

doc = Document()
doc.add_heading('Anexo de plazos - ejemplo ficticio', 0)
doc.add_paragraph('Todos los plazos son inventados para probar la lectura de tablas.')
doc.add_heading('3. Plazos de entrega', 1)
tab = doc.add_table(rows=1, cols=3)
for cell, text in zip(tab.rows[0].cells, ['Componente', 'Plazo', 'Condición']):
    cell.text = text
components = [('Conectividad', '45 días', 'Desde el acta de inicio'),
              ('Seguridad', '60 días', 'Desde el acta de inicio'),
              ('Almacenamiento', '75 días', 'Desde el acta de inicio'),
              ('Capacitación', '20 días', 'Después de la instalación'),
              ('Monitoreo', '30 días', 'Después de la instalación')]
for values in components:
    for cell, text in zip(tab.add_row().cells, values):
        cell.text = text
doc.save(DEST / 'plazos.docx')
budgets = [('Conectividad', '25000000'), ('Seguridad', '18000000'),
           ('Almacenamiento', '32000000'), ('Capacitación', '5000000'), ('Total Aurora', '80000000')]
csv_file('presupuesto.csv', [['Componente', 'Valor', 'Moneda'], *[[a, b, 'COP'] for a, b in budgets]])
csv_file('cantidades_historico.csv', [['Sede', 'Equipo', 'Cantidad', 'Unidad'], ['Amazonía', 'Switches', '6', 'unidades']])
csv_file('cantidades_borrador.csv', [['Sede', 'Equipo', 'Cantidad', 'Unidad'], ['Amazonía', 'Switches', '12', 'unidades']])
csv_file('inventario_otro.csv', [['Sede', 'Equipo', 'Cantidad', 'Unidad'], ['Amazonía', 'Switches', '99', 'unidades']])
csv_file('salud.csv', [['Servicio', 'Existencias', 'Unidad'], ['Urgencias', '28', 'botiquines'], ['Pediatría', '16', 'botiquines']])
csv_file('privado.csv', [['Componente', 'Cantidad'], ['MarcadorPrivadoAurora', '37']])
(DEST / 'operacion.md').write_text('''# 4. Operación y aceptación

Los respaldos de Aurora se conservan durante 21 días. El responsable de restauración es el equipo de operaciones.

## 4.1. Aceptación de conectividad

La aceptación de conectividad exige pruebas de cobertura, inventario firmado y acta de capacitación. No se declara aceptación automática.

## 4.2. Excepción documental

No hay desglose de impresoras por sede. El total nacional de impresoras es 40 y no determina la cantidad de Amazonía.
''', encoding='utf-8')

manifest = []
for name, title, state, family, project, category, kind in [
    ('cantidades_actual.pdf', 'Cantidades por sede', 'current', 'cantidades', 'Aurora · ficticio', 'Conectividad', 'Pliego'),
    ('plazos.docx', 'Plazos por componente', 'current', 'plazos', 'Aurora · ficticio', 'general', 'Anexo'),
    ('presupuesto.csv', 'Presupuesto Aurora', 'current', 'presupuesto', 'Aurora · ficticio', 'Presupuesto', 'Presupuesto'),
    ('cantidades_historico.csv', 'Cantidades anteriores', 'historical', 'cantidades', 'Aurora · ficticio', 'Conectividad', 'Pliego'),
    ('cantidades_borrador.csv', 'Propuesta de cantidades', 'draft', 'cantidades', 'Aurora · ficticio', 'Conectividad', 'Pliego'),
    ('inventario_otro.csv', 'Otro proyecto', 'current', 'cantidades', 'Boreal · ficticio', 'Conectividad', 'Inventario'),
    ('salud.csv', 'Insumos de salud', 'current', 'insumos', 'Salud · ficticio', 'Salud', 'Inventario'),
    ('privado.csv', 'Ejemplo sin permiso de nube', 'current', 'privado', 'Aurora · ficticio', 'general', 'Anexo'),
    ('operacion.md', 'Operación de Aurora', 'current', 'operacion', 'Aurora · ficticio', 'Operación', 'Manual'),
]:
    manifest.append(dict(file=name, title=title, family=family, version='1' if state == 'historical' else '2',
                         document_date='2026-01-01', block=category, status=state, allow_cloud=False,
                         project=project, document_type=kind))
(DEST / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

cases = []
def case(question, file=None, value=None, **kwargs):
    cases.append(dict(id=f'A{len(cases)+1:02}', question=question, project='Aurora · ficticio', status='current',
                      expected_file=file, expected_value=value, **kwargs))
for region, switches, aps in REGIONS:
    case(f'¿Cuántos switches se pide para {region}?', 'cantidades_actual.pdf', str(switches), evidence=[region, 'Switches'], page=2)
    case(f'¿Cuántos puntos de acceso se pide para {region}?', 'cantidades_actual.pdf', str(aps), evidence=[region, 'Puntos de acceso'], page=2)
    case(f'¿Cuántos equipos se pide para {region}?', 'cantidades_actual.pdf', str(switches+aps), evidence=[region, 'Total equipos'], page=2)
for component, value, _ in components:
    case(f'¿Cuál es el plazo de {component}?', 'plazos.docx', value, evidence=[component], section='3. Plazos')
for component, value in budgets:
    case(f'¿Cuál es el valor de {component}?', 'presupuesto.csv', value, evidence=[component])
case('¿Cuántas existencias tiene Urgencias?', 'salud.csv', '28', evidence=['Urgencias'])
cases[-1]['project'] = 'Salud · ficticio'
case('¿Cuántas existencias tiene Pediatría?', 'salud.csv', '16', evidence=['Pediatría'])
cases[-1]['project'] = 'Salud · ficticio'
case('¿Cuántos switches hay en Amazonía?', 'inventario_otro.csv', '99', evidence=['Amazonía'])
cases[-1]['project'] = 'Boreal · ficticio'
case('¿Cuántos switches hay en Amazonía?', 'cantidades_historico.csv', '6', evidence=['Amazonía'])
cases[-1]['status'] = 'historical'
case('¿Cuántos switches hay en Amazonía?', expected_status='conflict', claim_values=['9', '12'])
cases[-1]['status'] = 'active'
case('¿Cuántos switches hay en Amazonía?', expected_status='conflict', claim_values=['9', '6', '12'])
cases[-1]['status'] = 'all'
case('¿Cuántas impresoras tiene Amazonía?', 'operacion.md', expected_status='matches', no_claims=True, evidence=['40'])
case('Suma los switches de todas las sedes', expected_status='matches', no_claims=True)
case('¿Cuántos equipos tiene Antártida?', expected_status='matches', no_claims=True)
case('XZQJ998877', expected_status='insufficient', no_claims=True)
case('¿Qué pruebas de aceptación tiene conectividad?', 'operacion.md', expected_status='matches', no_claims=True, evidence=['cobertura'])
case('¿Cuánto tiempo se conservan los respaldos de Aurora?', 'operacion.md', expected_status='matches', no_claims=True, evidence=['21 días'])
assert len(cases) == 40
(ROOT / 'evaluation/structured_cases.json').write_text(json.dumps(cases, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'Created {len(manifest)} fictional documents and {len(cases)} reference cases.')
