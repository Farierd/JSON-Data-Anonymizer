# DataMask 8.4 – käyttöohje

DataMask on paikallinen selainohjelma JSON- ja XLSX-aineistojen pseudonymisointiin ja tiedostomuunnoksiin.

## Windows
Pura ZIP, avaa CMD kansiossa ja suorita:

```cmd
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```
Jatkossa voit käyttää Kaynnista.bat-tiedostoa. Selain avautuu automaattisesti. Sulje palvelin Ctrl+C komentokehotteessa.

## Aineiston käsittely

1. Avaa Käsittele aineistoa ja valitse JSON- tai XLSX-tiedosto.
2. Tarkista kaikki löydetyt kentät. Voit ottaa automaattiset ehdotukset käyttöön Valitse ehdotukset -painikkeella.
3. Valitse kentät ja avaa kunkin kentän Asetukset. Valitse käsittelymenetelmä ja tunnistesana. Sulje asetukset tarvittaessa. Valitse tarvittaessa aiempi palautustiedosto.
4. Esikatsele tulosta. Esikatselu näyttää rajatun otoksen todellisesta käsittelytuloksesta. Asetusten muuttaminen mitätöi esikatselun.
5. Suorita käsittely ja lataa tulos sekä palautustiedosto.

## Käsittelymenetelmät

- Satunnainen ja juokseva tunniste: palautettavissa palautustiedoston avulla.
- Peittäminen, vakioarvo, poistaminen ja tyhjentäminen: peruuttamattomia. Excelissä poistaminen tyhjentää solun.
- Säilyttäminen: arvo jätetään ennalleen.

## Palauttaminen

Avaa palautusnäkymä, valitse käsitelty aineisto ja palautustiedosto, suorita palautus ja lataa tulos. Älä käytä muodostettuja tunnisteita muuhun tarkoitukseen.

## Käsittelyprofiilit

Tallenna kenttävalinnat ja menetelmät profiiliksi. Voit tuoda ja viedä profiileja JSON-tiedostoina. Profiilin käyttö korvaa nykyiset valinnat; uudet kentät jäävät valitsematta. Käytä vientiä varmuuskopiona.

## Käsittelyraportti

Raportti näyttää viimeisimmän onnistuneen käsittelyn lukumäärät ja käsittelyajan nykyisessä työtilassa.

## Tiedostomuunnokset

Avaa Tiedostomuunnokset, valitse JSON tai XLSX ja lataa muunnettu tiedosto. Muunnos ei ole häviötön eikä pseudonymisoi aineistoa.

## Väriteemat ja navigaatio

Valitse Vihreä vaalea, Harmaa tumma tai Automaattinen. Automaattinen seuraa käyttöjärjestelmän teemaa. Satunnainen palvelinportti voi nollata selaimeen tallennetun valinnan. Hallintasivuille siirtyminen säilyttää aineiston; käsittelyn ja palautuksen välillä vaihtaminen tyhjentää työtilan.

## Turvallinen käyttö ja rajoitukset

- Käytä testiaineistoa. Älä käsittele oikeita henkilötietoja ennen organisaation hyväksyntää. Palautustiedosto on salaamaton.
- Esikatselu, profiilien kenttänimet ja vakioarvot voivat sisältää luottamuksellista tietoa. Tarkista myös selaimen latauskansio.
- Excelin ensimmäinen rivi on otsikkorivi; samannimiset sarakkeet käsitellään yhdessä. Kaavat, kommentit, metatiedot ja piilotetut tiedot eivät puhdistu automaattisesti. Päivämäärätyypit eivät ole tuettuja valituissa sarakkeissa.
- Tiedostoraja on 20 Mt ja XLSX-tiedoston purettu kokoraja 100 Mt. Asennus tarvitsee pakettilähteen; käyttö ei tarvitse internetiä.
- JSONin rakenne ja arvotyypit palautuvat, eivät alkuperäiset välilyönnit.

Lisää käyttöohjeita löydät ohjelman Ohjeet-välilehdeltä.

## Osittainen pseudonymisointi

Valitse Tag-kenttä ja menetelmä Osittainen pseudonymisointi. Anna tunnistesana Kohde, erotin ` - `, käsiteltäväksi osaksi ennen erotinta ja erottimeksi ensimmäinen. Esikatsele ja tallenna. Sama kohde saa saman tunnisteen samalla palautuskartalla. Puuttuva erotin tai muu kuin tekstiarvo keskeyttää käsittelyn (null ohitetaan). Palautus edellyttää muuttumatonta koko käsiteltyä arvoa. Säilytetty osa voi edelleen sisältää luottamuksellisia tietoja.

### Automaattiset ehdotukset

Tunnistus ehdottaa myös opiskelija- ja henkilöstökenttiä, vapaata tekstiä sekä mittari-, laite-, laitos-, sensori- ja Tag-tunnisteita. Tarkista ehdotukset ja menetelmä ennen käsittelyä: Tag-kentälle voit valita osittaisen pseudonymisoinnin. Ehdotus ei todista tiedon olevan luottamuksellinen.

## Automaattisen tunnistuksen asetukset

Avaa Kentät ja käsittelymenetelmät -kohdan tunnistusasetukset. Valitse tunnistusprofiili ennen aineiston lataamista tai paina Päivitä ehdotukset. Nykyiset käsittelyvalinnat eivät muutu. Lataa säännöt, muokkaa kenttänimiä, tunnistesanaa, kuvausta, ryhmää ja vastaavuutta tai lisää oma sääntö. Käytössä-valinta ottaa säännön käyttöön tai pois. Tallenna säännöt ja päivitä ehdotukset. Säännöt tallentuvat paikalliseen config/detection_rules.json-tiedostoon. Henkilötietojen muototunnistus toimii edelleen Kaikki- ja Henkilötiedot-profiileissa.
