from pathlib import Path
FIRMA=b'MILLER_085EB0_B56A_B56F_74707_43207\n'
def insertar(b):
    ref=b'{0x00B561u, 1u, 13460u, L"miller_b561.wav"},'
    fin=b'{0x00B578u, 1u, 12116u, L"01023.wav"},'
    if b.count(ref)!=1 or b.count(fin)!=1 or b'0x00B56Au' in b or b'0x00B56Fu' in b:
        raise ValueError('Mezclador inesperado para los avisos de la llave')
    p=b.index(ref)+len(ref)
    if b[p:b.index(fin)].strip() or b.index(fin)<=p:
        raise ValueError('Orden imprevisto de las voces de Miller')
    return (b[:p]+b'\n    {0x00B56Au, 2u, 3937u, L"miller_b56a.wav"},'
            +b'\n    {0x00B56Fu, 2u, 3562u, L"miller_b56f.wav"},'+b[p:])
def aplicar(b,src):
    marca=Path(src)/'source/miller_extra.generated'
    if not marca.exists():return b
    if marca.read_bytes()!=FIRMA:raise ValueError('Marca de instalación de Miller incorrecta')
    return insertar(b)
