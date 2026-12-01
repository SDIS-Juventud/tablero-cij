# calcular_mortalidad.py — Dimensión 4: Salud integral y autocuidado
# Llena las hojas Mort_Bogota, Mort_Causas y Mort_Localidad de tablero-cij-compartido/dim4/datos-dim4.xlsx con las
# muertes de jóvenes de 15 a 29 años del archivo «Causas de mortalidad» de SaluData y las tasas por 100.000 con las
# proyecciones SDP-DANE de agosto de 2025 (las mismas de dim1). Después se corre actualizar_mortalidad.py.
#
# Uso:
#   1. Bajar osb_demografia-causasmortalidadin.csv de datosabiertos.bogota.gov.co (conjunto mortalidad) y guardarlo
#      en dim4/fuentes/mortalidad/
#   2. Correr: python dim4/calcular_mortalidad.py
#   3. Correr: python dim4/actualizar_mortalidad.py
#
# SaluData publica la edad en grupos de cinco años, por eso va de 15 a 29 y no de 14 a 28. Bogotá incluye las
# muertes de residentes sin localidad conocida («Sin Dato»), que no aparecen en ninguna localidad.

import os

import openpyxl
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(SCRIPT_DIR)
MUERTES = os.path.join(SCRIPT_DIR, 'fuentes', 'mortalidad', 'osb_demografia-causasmortalidadin.csv')
PROYECCIONES = os.path.join(RAIZ, 'dim1', 'fuentes', 'SDP-Dane',
                            '202512_localidad_proyeccion_retroproyeccion_poblacion_2005_2035_ago25_0.xlsx')
EXCEL = os.path.join(RAIZ, 'tablero-cij-compartido', 'dim4', 'datos-dim4.xlsx')

DESDE = 2018                 # primer año de la serie del tablero
PRELIMINAR = 2025            # la ficha de SaluData dice finales hasta 2024
GRUPOS = ['15 a 19', '20 a 24', '25 a 29']


def poblacion_15_29():
    """Personas de 15 a 29 años por año y localidad (cabecera más rural), y Bogotá con las 20 localidades"""
    p = pd.read_excel(PROYECCIONES, header=5).dropna(subset=['AÑO'])
    p['n'] = p[[f'Total {e} años' for e in range(15, 30)]].sum(axis=1)
    por_loc = p.groupby(['AÑO', 'Nombre Localidad'])['n'].sum()
    bogota = p.groupby('AÑO')['n'].sum()
    return por_loc, bogota


def tasa(muertes, poblacion):
    return round(100000 * muertes / poblacion, 1)


def escribir(ws, inicio, filas):
    """Escribe las filas desde la fila inicio y borra lo que sobre de antes"""
    for r in range(inicio, ws.max_row + 1):
        for c in range(1, ws.max_column + 1):
            ws.cell(r, c).value = None
    for i, fila in enumerate(filas):
        for j, v in enumerate(fila):
            ws.cell(inicio + i, j + 1).value = v


def main():
    d = pd.read_csv(MUERTES, sep=';', encoding='utf-8-sig', dtype=str)
    d = d[d['GRUPO DE EDAD'].isin(GRUPOS)].copy()
    d['n'] = pd.to_numeric(d['TOTAL MUERTES'])
    d['anio'] = d['ANO'].astype(int)
    d = d[d['anio'] >= DESDE]
    por_loc, bogota = poblacion_15_29()
    ultimo = d['anio'].max()
    etiqueta = lambda a: f'{a}p' if a >= PRELIMINAR else a  # noqa: E731

    serie = []
    for a, x in d.groupby('anio'):
        serie.append([etiqueta(a), int(x['n'].sum()), int(x.loc[x['SEXO'] == 'Hombres', 'n'].sum()),
                      int(x.loc[x['SEXO'] == 'Mujeres', 'n'].sum()), tasa(x['n'].sum(), bogota[a])])

    u = d[d['anio'] == ultimo]
    causas = u.groupby('DESCRIPCION LISTA 6/67')['n'].sum().sort_values(ascending=False).head(10)
    locs = u[u['LOCALIDAD'] != 'Sin Dato'].groupby('LOCALIDAD')['n'].sum()
    localidades = sorted(([loc, int(n), tasa(n, por_loc[(ultimo, loc)])] for loc, n in locs.items()),
                         key=lambda f: f[2], reverse=True)

    wb = openpyxl.load_workbook(EXCEL)
    escribir(wb['Mort_Bogota'], 2, serie)
    wb['Mort_Causas']['B1'] = etiqueta(ultimo)
    escribir(wb['Mort_Causas'], 3, [[c, int(n)] for c, n in causas.items()])
    wb['Mort_Localidad']['B1'] = etiqueta(ultimo)
    escribir(wb['Mort_Localidad'], 3, localidades)
    wb.save(EXCEL)

    print(f'Mortalidad de 15 a 29 años, {DESDE} a {ultimo}:')
    for f in serie:
        print(f'  {f[0]}: {f[1]:,}'.replace(',', '.') + f' muertes, tasa {f[4]}'.replace('.', ','))
    sin_dato = int(u.loc[u['LOCALIDAD'] == 'Sin Dato', 'n'].sum())
    print(f'  {len(localidades)} localidades; {sin_dato} muertes sin localidad cuentan solo en Bogotá')
    assert sum(f[1] for f in localidades) + sin_dato == serie[-1][1], 'las localidades no suman Bogotá'
    print(f'Excel actualizado: {EXCEL}')


if __name__ == '__main__':
    main()
