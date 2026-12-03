# DataMask 8.0
Paikallinen selainliittymä JSON- ja XLSX-pseudonymisointiin. Ei CDN-palveluita. Palvelin kuuntelee vain 127.0.0.1-osoitteessa satunnaisessa portissa.

## Windows
Pura ZIP, avaa CMD kansiossa ja suorita:

```cmd
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```
Jatkossa voit käyttää Kaynnista.bat-tiedostoa. Selain avautuu automaattisesti. Sulje palvelin Ctrl+C komentokehotteessa.

## Käyttö
Valitse JSON tai XLSX, valitse automaattisesti löydetyt kentät ja anna tunnistesanat. Valitse tarvittaessa aiempi palautustiedosto. Suorita ja lataa sekä tulos että palautustiedosto. Palautusnäkymässä valitse tulos ja palautustiedosto, suorita ja lataa tulos. Teema muistetaan selaimessa saman osoitteen ja portin sisällä; satunnainen portti voi nollata valinnan käynnistysten välillä. Esikatselu näyttää rajatun otoksen todellisesta käsittelytuloksesta.

## Rajoitukset ja turvallisuus
Palautustiedosto on salaamaton. Älä käytä oikeita henkilötietoja ennen organisaation hyväksyntää. Excelin ensimmäinen rivi on otsikkorivi; samannimiset sarakkeet käsitellään yhdessä. Kaavat, kommentit, metatiedot ja piilotetut tiedot eivät puhdistu automaattisesti. Päivämäärätyypit eivät ole tuettuja valituissa sarakkeissa. Palautus etsii tunnisteita kaikista arvoista; älä käytä tunnisteita muuhun tarkoitukseen. JSONin rakenne ja arvotyypit palautuvat, eivät alkuperäiset välilyönnit. JSON-XLSX-muunnos on erillinen toiminto. Tiedostoraja 20 Mt, XLSX purettuna 100 Mt. Riippuvuuksien ajantasaista haavoittuvuustarkastusta ei tehty. Asennus tarvitsee pakettilähteen; käyttö ei tarvitse internetiä. Käytä testiaineistoa. Selaimen lataukset voivat tallentua oletuskansioon. 

## Versio 7.0
Kenttien tunnistus ehdottaa tunnistesanoja nimen ja enintaan 100 ei-tyhjan arvon perusteella. Valitse ehdotukset -painike ottaa ehdotukset kayttoon. Tarkista aina kaikki kentat itse. Esikatselu kasittelee koko aineiston ja nayttaa rajatun otoksen ennen ja jalkeen. JSON-listasta naytetaan enintaan 10 alkiota, Excelista enintaan 5 valilehtea, 11 rivia ja 50 saraketta; tekstia rajataan 30 000 merkkiin. Esikatselu voi sisaltaa henkilötietoja. Muuttamattomilla asetuksilla tallennetaan sama tulos; asetusten muuttaminen mitatoi esikatselun.

## Versio 7.1
Kenttäkohtaiset menetelmät: satunnainen ja juokseva tunniste (palautettavat), peittäminen, vakioarvo, poistaminen ja tyhjentäminen (peruuttamattomat), sekä säilyttäminen. JSON-listan poistettavat alkiot poistuvat listasta; Excelissä poistaminen ja tyhjentäminen tyhjentävät solun. Kaavat ja otsikot eivät kuulu käsittelyyn. Juoksevan tunnisteen palautustiedosto vaatii version 7.1. Raportti sisältää lukumäärät ja käsittelyajan, ei alkuperäisiä arvoja. Excel-rivimäärä sisältää mahdolliset tyhjät rivit. Raportti syntyy onnistuneesta käsittelystä. Windows- ja selaintestaus tekemättä.

## Versio 7.2

Käsittelyprofiilit tallentavat kenttävalinnat, menetelmät, tunnistesanat ja numerosarjan pituuden selaimen localStorageen. Profiilit voi viedä ja tuoda JSON-tiedostona. Tallennus on selain- ja osoitekohtainen; käytä vientiä varmuuskopiona. Profiilin käyttö korvaa valinnat, kohdistaa ne täsmällisiin kenttänimiin ja jättää uudet kentät valitsematta. Profiili ei sisällä aineistoa tai palautuskarttaa, mutta kenttänimet ja itse kirjoitetut vakioarvot voivat olla luottamuksellisia.

Sivuvalikossa ovat käsittely, palautus, profiilit, raportti ja ohjeet. Hallintasivuille siirtyminen säilyttää nykyisen aineiston; käsittelyn ja palautuksen välillä vaihtaminen tyhjentää työtilan. Raportti näyttää viimeisimmän onnistuneen käsittelyn nykyisessä työtilassa.

## v7.3: Tiedostomuunnokset
Avaa Tiedostomuunnokset, valitse JSON tai XLSX ja lataa muunnettu tiedosto. Sisäkkäiset JSON-arvot tallennetaan Exceliin tekstinä. Excelin välilehdet ovat JSON-objektin avaimia. Muunnos ei ole häviötön eikä pseudonymisoi. Katso Ohjeet-välilehti.

## v7.4: Väriteemat

Valitse Vihreä vaalea, Harmaa tumma tai Automaattinen. Automaattinen seuraa käyttöjärjestelmän väriteemaa. Ohjeet-välilehti on päivitetty.


## Kehittajan testaus (v7.5-testipaketti)

Asenna `python -m pip install -r requirements-dev.txt` ja suorita `python scripts/run_tests.py` tai Windowsissa Testaa.bat. Raportti: reports/testiraportti.html. Kattavuus: reports/coverage_html/index.html. Epäonnistuneet testit palauttavat virhekoodin. Käyttäjän Ohjeet-välilehti säilyy käyttöoppaana.

## Kansiorakenne v8.0

- `core/`: käsittelylogiikka.
- `handlers/`: tiedostojen lukeminen ja kentät.
- `server/`: HTTP-palvelin ja rajapinta.
- `static/css/` ja `static/js/`: käyttöliittymä.
- `tests/unit/`, `tests/integration/`, `tests/fixtures/`: testit ja keinotekoinen aineisto.
- `scripts/`: testikäynnistin.
- `reports/`: muodostuvat raportit (ei Gitiin).

Ei uusia kehittäjätyökaluja tai riippuvuuksia.
