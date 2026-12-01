# actualizar_discapacidad.py — Dimensión 4: Salud integral y autocuidado
# Cuenta los jóvenes con discapacidad certificada a partir del archivo «Población con discapacidad certificada en
# Bogotá D.C.» de SaluData (datos abiertos) y genera data/discapacidad.json.
# El archivo trae una fila por persona: el programa solo cuenta, nunca imprime filas.
#
# Uso:
#   1. Bajar el CSV de datosabiertos.bogota.gov.co (conjunto personas-certificadas-con-discapacidad-en-bogota-d-c)
#   2. Guardarlo en dim4/fuentes/discapacidad/ con la fecha de actualización en el nombre
#      (osb_demografia-discapacidad_AAAA-MM-DD.csv); el programa usa el más reciente
#   3. Actualizar ACTUALIZACION y correr: python dim4/actualizar_discapacidad.py

import os
import csv
import json

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FUENTES_DIR = os.path.join(SCRIPT_DIR, 'fuentes', 'discapacidad')
DATA_DIR = os.path.join(SCRIPT_DIR, 'data')

ACTUALIZACION = '25/11/2026'  # fecha del archivo en datos abiertos

# Jóvenes según la Ley 1622 de 2013: la edad es la que tenía la persona al certificarse
EDAD_MIN, EDAD_MAX = 14, 28

# Estas filas cuentan en Bogotá pero no en ninguna localidad
SIN_LOCALIDAD = {'Traslados', 'Localidad Desconocida'}

CATEGORIAS = [
    ('DISCAPACIDAD_MULTIPLE', 'Discapacidad múltiple'),
    ('DISCAPACIDAD_INTELECTUAL', 'Discapacidad intelectual'),
    ('DISCAPACIDAD_FISICA', 'Discapacidad física'),
    ('DISCAPACIDAD_PSICOSOCIAL', 'Discapacidad psicosocial'),
    ('DISCAPACIDAD_AUDITIVA', 'Discapacidad auditiva'),
    ('DISCAPACIDAD_VISUAL', 'Discapacidad visual'),
    ('DISCAPACIDAD_SORDOCEGUERA', 'Sordoceguera'),
]


def encontrar_csv(carpeta):
    """El CSV de datos más reciente por nombre, sin los metadatos"""
    archivos = sorted(f for f in os.listdir(carpeta)
                      if f.startswith('osb_demografia-discapacidad_') and f.endswith('.csv'))
    if not archivos:
        print(f'ERROR: No se encontró osb_demografia-discapacidad_AAAA-MM-DD.csv en {carpeta}')
        return None
    return os.path.join(carpeta, archivos[-1])


def procesar(ruta_csv):
    conteo_tipo = {col: 0 for col, _ in CATEGORIAS}
    conteo_localidad = {}
    total = total_bogota = 0
    anios = set()

    with open(ruta_csv, 'r', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f, delimiter=';'):
            total_bogota += 1
            anios.add(row['AÑO'])
            if not EDAD_MIN <= int(row['EDAD']) <= EDAD_MAX:
                continue
            total += 1
            localidad = row['NOMBRE_LOCALIDAD'].strip()
            if localidad not in SIN_LOCALIDAD:
                conteo_localidad[localidad] = conteo_localidad.get(localidad, 0) + 1
            for col, _ in CATEGORIAS:
                if row[col].strip().lower() == 'si':
                    conteo_tipo[col] += 1

    por_tipo = sorted(({'tipo': col.replace('DISCAPACIDAD_', '').lower(), 'nombre': nombre, 'cantidad': conteo_tipo[col]}
                       for col, nombre in CATEGORIAS), key=lambda x: x['cantidad'], reverse=True)
    por_localidad = sorted(({'localidad': k, 'cantidad': v} for k, v in conteo_localidad.items()),
                           key=lambda x: x['cantidad'], reverse=True)
    sin_localidad = f'{total - sum(conteo_localidad.values()):,}'.replace(',', '.')  # con punto de miles

    return {
        'corte': f'{min(anios)} – {max(anios)}',
        'fecha_actualizacion': ACTUALIZACION,
        'total_jovenes_discapacidad': total,
        'total_bogota': total_bogota,
        'nota': (f'Jóvenes de {EDAD_MIN} a {EDAD_MAX} años: personas que tenían esa edad cuando se certificaron, '
                 f'entre {min(anios)} y {max(anios)}. Una persona puede tener más de un tipo de discapacidad. '
                 f'El total de jóvenes incluye {sin_localidad} personas trasladadas o sin localidad conocida, que no '
                 'aparecen en ninguna localidad. Fuente: Secretaría Distrital de Salud – Observatorio de Salud de '
                 f'Bogotá, SaluData. Fecha de actualización de la fuente: {ACTUALIZACION}. Los datos son preliminares '
                 'y la fuente realiza actualizaciones permanentes.'),
        'por_tipo': por_tipo,
        'por_localidad': por_localidad,
    }


def main():
    print('=' * 60)
    print('Actualización — Dimensión 4: Discapacidad')
    print('=' * 60)
    archivo = encontrar_csv(FUENTES_DIR)
    if not archivo:
        return
    print(f'  Archivo: {os.path.basename(archivo)}')
    datos = procesar(archivo)
    # cada localidad y los sin localidad tienen que sumar el total de jóvenes
    assert sum(l['cantidad'] for l in datos['por_localidad']) <= datos['total_jovenes_discapacidad']
    print(f'  Jóvenes de {EDAD_MIN} a {EDAD_MAX} años: {datos["total_jovenes_discapacidad"]:,} de '
          f'{datos["total_bogota"]:,} personas certificadas'.replace(',', '.'))
    os.makedirs(DATA_DIR, exist_ok=True)
    ruta = os.path.join(DATA_DIR, 'discapacidad.json')
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    print(f'  {ruta}')


if __name__ == '__main__':
    main()
