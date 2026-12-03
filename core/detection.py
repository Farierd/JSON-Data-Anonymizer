import re

def suggest(path, values):
    name = re.sub('[^a-z0-9]', '', path.lower().translate(str.maketrans('äöå', 'aoa')))
    rules = [(('etunimi', 'firstname', 'givenname'), 'Nimi'), (('sukunimi', 'lastname', 'surname', 'familyname'), 'Sukunimi'), (('email', 'sahkoposti', 'sposti'), 'Sposti'), (('hetu', 'henkilotunnus', 'personalidentitycode'), 'Hetu'), (('puhelin', 'phone', 'mobile'), 'Puhelin'), (('opiskelijanumero', 'studentid', 'studentnumber'), 'Opiskelija'), (('henkilostonumero', 'employeeid'), 'Henkilo'), (('osoite', 'address'), 'Osoite'), (('kaupunki', 'city', 'postinumero', 'postalcode'), 'Sijainti'), (('syntymaaika', 'birthdate', 'dateofbirth'), 'Syntyma'), (('nimi', 'fullname', 'name'), 'Nimi')]
    for names, prefix in rules:
        if any((name.endswith(n) for n in names)):
            return {'prefix': prefix, 'reason': 'Kentän nimi'}
    for v in values:
        if not isinstance(v, str):
            continue
        if re.fullmatch('[^\\s@]+@[^\\s@]+\\.[^\\s@]+', v):
            return {'prefix': 'Sposti', 'reason': 'Sähköpostin muoto'}
        if re.fullmatch('\\d{6}[+\\-ABCDEFYXWVU]\\d{3}[0-9A-Z]', v):
            return {'prefix': 'Hetu', 'reason': 'Henkilötunnuksen muoto (ei tarkistettu)'}
        if re.fullmatch('(?:\\+358|0)[0-9 ()-]{6,15}', v):
            return {'prefix': 'Puhelin', 'reason': 'Mahdollinen puhelinnumero'}
    return None
