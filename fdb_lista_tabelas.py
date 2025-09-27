# -*- coding: utf-8 -*-
import fdb
from pathlib import Path

# === CONFIGURAÇÕES ===
HOST    = 'localhost'
DB      = r'D:\Documentos\Leandro\Programacao\BancoDados\BANCO.FDB'
USER    = 'sysdba'
PWD     = 'masterkey'
CHARSET = 'UTF8'
OUT_TXT = Path(r'd:\inventario_firebird.txt')

SQL = """
SELECT
  TRIM(r.RDB$RELATION_NAME)                           AS TABLE_NAME,
  f.RDB$FIELD_POSITION                                 AS ORD,
  TRIM(f.RDB$FIELD_NAME)                               AS COLUMN_NAME,
  TRIM(f.RDB$FIELD_SOURCE)                             AS DOMAIN_NAME,
  TRIM(t.RDB$TYPE_NAME)                                AS BASE_TYPE,
  fld.RDB$FIELD_SUB_TYPE                               AS SUBTYPE,
  fld.RDB$FIELD_LENGTH                                 AS LEN,
  fld.RDB$FIELD_PRECISION                              AS NUM_PREC,
  fld.RDB$FIELD_SCALE                                  AS NUM_SCALE,
  CASE WHEN f.RDB$NULL_FLAG = 1 THEN 'NO' ELSE 'YES' END AS NULLABLE,
  TRIM(f.RDB$DEFAULT_SOURCE)                           AS DEFAULT_SRC,
  CASE
    WHEN EXISTS (
      SELECT 1
      FROM RDB$RELATION_CONSTRAINTS rc
      JOIN RDB$INDEX_SEGMENTS     ix ON ix.RDB$INDEX_NAME = rc.RDB$INDEX_NAME
      WHERE rc.RDB$RELATION_NAME = r.RDB$RELATION_NAME
        AND rc.RDB$CONSTRAINT_TYPE = 'PRIMARY KEY'
        AND ix.RDB$FIELD_NAME = f.RDB$FIELD_NAME
    ) THEN 'YES' ELSE 'NO'
  END                                                   AS IS_PK,
  CASE WHEN fld.RDB$COMPUTED_BLR IS NOT NULL THEN 'YES' ELSE 'NO' END AS COMPUTED,
  TRIM(COALESCE(f.RDB$DESCRIPTION, fld.RDB$DESCRIPTION)) AS DESCRIPTION
FROM RDB$RELATIONS r
JOIN RDB$RELATION_FIELDS f ON f.RDB$RELATION_NAME = r.RDB$RELATION_NAME
JOIN RDB$FIELDS          fld ON fld.RDB$FIELD_NAME   = f.RDB$FIELD_SOURCE
LEFT JOIN RDB$TYPES       t  ON t.RDB$FIELD_NAME     = 'RDB$FIELD_TYPE'
                            AND t.RDB$TYPE          = fld.RDB$FIELD_TYPE
WHERE r.RDB$SYSTEM_FLAG = 0
  AND r.RDB$VIEW_BLR IS NULL
ORDER BY TABLE_NAME, ORD
"""

def fmt_type(row: dict) -> str:
    base   = row['BASE_TYPE'] or ''
    sub    = row['SUBTYPE']
    length = row['LEN']
    prec   = row['NUM_PREC']
    scale  = row['NUM_SCALE']

    if base in ('VARYING', 'TEXT', 'CSTRING'):
        if base == 'VARYING':
            return f"VARCHAR({length})"
        elif base == 'TEXT':
            return f"CHAR({length})"
        else:
            return f"CSTRING({length})"

    if base in ('SHORT', 'LONG', 'INT64'):
        if prec and scale and scale < 0:
            return f"DECIMAL({prec},{abs(scale)})"
        return base

    if base == 'BLOB':
        if sub == 1:
            return "BLOB SUB_TYPE TEXT"
        elif sub in (0, None):
            return "BLOB"
        else:
            return f"BLOB SUB_TYPE {sub}"

    return base or 'UNKNOWN'

def main():
    con = fdb.connect(host=HOST, database=DB, user=USER, password=PWD, charset=CHARSET)
    cur = con.cursor()
    cur.execute(SQL)

    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]

    by_table = {}
    for r in rows:
        rec = dict(zip(cols, r))
        tbl = rec['TABLE_NAME']
        by_table.setdefault(tbl, []).append(rec)

    lines = []
    lines.append("INVENTÁRIO DE METADADOS – FIREBIRD\n")
    for tbl in sorted(by_table.keys()):
        lines.append("=" * 100)
        lines.append(f"TABELA: {tbl}")
        lines.append("-" * 100)
        lines.append("{:<4} {:<30} {:<28} {:<12} {:<6} {:<8} {:<9} {:<6} {:<3} {:<22} {}".format(
            "Ord", "Coluna", "Tipo", "Dominio", "Len", "NumPrec", "NumScale", "Null", "PK", "Default", "Descrição"
        ))
        lines.append("-" * 100)
        for rec in sorted(by_table[tbl], key=lambda x: x['ORD']):
            type_str = fmt_type(rec)
            lines.append("{:<4} {:<30} {:<28} {:<12} {:<6} {:<8} {:<9} {:<6} {:<3} {:<22} {}".format(
                rec['ORD'],
                rec['COLUMN_NAME'],
                type_str,
                (rec['DOMAIN_NAME'] or '')[:12],
                rec['LEN'] or 0,
                rec['NUM_PREC'] or 0,
                rec['NUM_SCALE'] or 0,
                'Y' if rec['NULLABLE'] == 'YES' else 'N',
                'Y' if rec['IS_PK'] == 'YES' else 'N',
                (rec['DEFAULT_SRC'] or '').replace('\n', ' ')[:22],
                (rec['DESCRIPTION'] or '')
            ))
        lines.append("")

    OUT_TXT.write_text("\n".join(lines), encoding='utf-8')
    print(f"OK! Relatório salvo em: {OUT_TXT}")

if __name__ == "__main__":
    main()
