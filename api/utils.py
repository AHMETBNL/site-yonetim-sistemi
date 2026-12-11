def normalize_blok_filter(blok_param: str) -> str:
    """
    ?blok=A veya ?blok=A Blok gibi filtre parametrelerini veritabanındaki
    standart 'A Blok' biçimine dönüştürür.
    """
    temiz = (blok_param or '').strip()
    if not temiz or temiz.lower() in ('tumu', 'tümü', 'all'):
        return ''
    if len(temiz) == 1 and temiz.isalpha():
        return f'{temiz.upper()} Blok'
    parcalar = temiz.split()
    if len(parcalar) == 2 and parcalar[1].lower() == 'blok':
        return f'{parcalar[0].upper()} Blok'
    return temiz
